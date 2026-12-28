"""b13667 Windows Vulkan bridge. No runtime acquisition, implicit CPU retry or KV compression."""
import re
import subprocess
from dataclasses import replace
import hardware_governor as h
import hardware_discovery as hd
import real_model_probe as real
import ggml_native_probe as native

DLL_SHA="175198bf27492169d59c39ac6608fc91ae84684296a45ff6a8f961aeceecdc09"
NAME=r"NVIDIA GeForce RTX 3070(?: Laptop GPU)?"
WORKSPACE=768*h.MIB
STAGING=512*h.MIB


def adapter():
    rows=hd.nvidia_metadata()
    h.require(rows and len(rows)==1,"HOLD_GPU_INVENTORY")
    row=rows[0]
    h.require(re.fullmatch(NAME,row["name"]) and 7900*h.MIB<=row["vram_total"]<=8*h.GIB,
              "HOLD_GPU_TARGET")
    return row


def verify_dll(folder):
    h.require(native.file_sha(folder/"ggml-vulkan.dll")==DLL_SHA,"HOLD_VULKAN_DLL")


def identify(server, env):
    """Pinned model-free registry query only. Ignore unrelated Intel adapters."""
    verify_dll(server.parent)
    try:
        p=subprocess.run([str(server),"--list-devices"],cwd=server.parent,env=env,
                         stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                         timeout=20,check=True)
    except subprocess.SubprocessError as exc:
        raise ValueError("HOLD_VULKAN_PROBE") from exc
    row=adapter()
    capability=hd.command("nvidia-smi",["--query-gpu=compute_cap","--format=csv,noheader,nounits"])
    h.require(capability and capability.strip()==b"8.6","HOLD_GPU_SM86")
    matches=re.findall(r"^\s*(Vulkan[0-9]+): "+re.escape(row["name"])+
                       r" \(([0-9]+) MiB, ([0-9]+) MiB free\)\s*$",p.stdout.decode("utf8","replace"),re.M)
    h.require(len(matches)==1,"HOLD_VULKAN_DEVICE")
    device,total,free=matches[0]
    h.require(0<int(free)<int(total) and abs(int(total)*h.MIB-row["vram_total"])<=256*h.MIB,
              "HOLD_VULKAN_MEMORY")
    return dict(device=device,name=row["name"],identity=h.identity(row_key(row)),
                engine_free=int(free)*h.MIB,total=row["vram_total"])


def row_key(row):
    return [row[k] for k in ("device_sha256","name","bus","driver","vram_total")]


def live(gpu):
    row=adapter()
    h.require(h.identity(row_key(row))==gpu["identity"],"HOLD_GPU_CHANGED")
    h.require(row["vram_free"]>=h.GIB,"HOLD_VRAM_RESERVE")
    return row["vram_free"]


def placement(mapping,geometry,kv,free):
    """Offload a contiguous suffix. Embeddings and output remain on CPU."""
    layers=geometry.get("block_count")
    h.require(kv and type(layers) is int and 0<layers<=512,"HOLD_GPU_KV_GEOMETRY")
    sizes=[0]*layers
    for name,item in mapping["tensors"].items():
        if not name.startswith("blk."):
            continue
        match=re.match(r"blk\.([0-9]{1,3})\.",name)
        h.require(match and int(match[1])<layers,"HOLD_GPU_LAYER_INDEX")
        sizes[int(match[1])]+=item["bytes"]
    h.require(all(sizes) and sum(sizes)<=mapping["file_bytes"],"HOLD_GPU_LAYER_COVERAGE")
    weights=count=0
    per=(kv+layers-1)//layers
    for size in reversed(sizes):
        if weights+size+WORKSPACE+(count+1)*per>free-h.GIB:
            break
        weights+=size
        count+=1
    h.require(count>0,"HOLD_GPU_NO_LAYER_FITS")
    return dict(layers=layers,offloaded=count,weight_bytes=weights,kv_gpu_bytes=count*per,
                kv_cpu_bytes=(layers-count)*per,workspace_bytes=WORKSPACE,
                vram_need=weights+WORKSPACE+count*per,free_at_plan=free)


def route(model,hardware,volume,cap,sample,role,work,scope,layout):
    n=layout["layers"]
    ops=("input",)+tuple("blk."+str(i) for i in range(n))+("output",)
    coarse=replace(model,operators=ops)
    schedule=tuple((node,"GPU" if n-layout["offloaded"]<i<=n else "CPU")
                   for i,node in enumerate(ops))
    weights=layout["weight_bytes"]
    return h.Route(name=role+"-GPU",role=role,model=coarse,runtime_sha256=real.SERVER_SHA,
                   hardware_sha256=hardware,volume_sha256=volume,scope=scope,workload=work,
                   device="HYBRID",schedule=schedule,need=(cap,cap,layout["vram_need"],0),
                   resident=(model.file_bytes-weights,weights,model.file_bytes),
                   io_policy="RESIDENT",cache_bytes=0,prefetch_bytes=0,compute_ms=None,
                   verify_ms=None,moves=(),admitted=True,sample=sample)


def flags(base,gpu,layout):
    result=list(base)
    result[result.index("--n-gpu-layers")+1]=str(layout["offloaded"])
    return result+["--device",gpu["device"],"--split-mode","none","--main-gpu","0",
                   "--cache-type-k","f16","--cache-type-v","f16","--log-colors","off"]


def witness(path,gpu,layout):
    # Inspect startup only, before sending user data. Never export log contents.
    with path.open("rb") as f:
        raw=f.read(4*h.MIB+1)
    h.require(len(raw)<=4*h.MIB,"HOLD_GPU_LOG_BOUND")
    text=raw.decode("utf8","replace")
    dev=re.escape(gpu["device"])
    h.require(re.search(r"using device "+dev+r" \("+re.escape(gpu["name"])+r"\)",text),
              "HOLD_GPU_DEVICE_WITNESS")
    found=re.findall(r"offloaded (\d+)/(\d+) layers to GPU",text)
    h.require(found==[(str(layout["offloaded"]),str(layout["layers"]+1))],"HOLD_GPU_OFFLOAD_WITNESS")
    buffers=re.findall(r"\b"+dev+r" +model buffer size = +([0-9]+\.[0-9]+) MiB",text)
    h.require(len(buffers)==1 and float(buffers[0])>0 and
              float(buffers[0])*h.MIB>=layout["weight_bytes"]*.95,"HOLD_GPU_BUFFER_WITNESS")
    return dict(status="BACKEND_REPORTED_OFFLOAD",model_buffer_mib=float(buffers[0]),
                device=gpu["device"],layers=layout["offloaded"])

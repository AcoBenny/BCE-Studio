"""Site-specific admission for one observed, signed Windows AMSI provider."""

from pathlib import Path, PureWindowsPath

PANDA_CLSID = "{00000000-F5E7-4174-8CF2-988A26C370F2}"
PANDA_PATH = r"C:\Program Files (x86)\Panda Security\Panda Security Protection\x64\PSINOAV.dll"
PANDA_SHA256 = "0207e6af09d5f50864ffe57a24d84ab6b651c57ba0c9aca6140fc09df724b65b"
PANDA_PUBLISHER = "Microsoft Windows Hardware Compatibility Publisher"
PANDA_ORIGIN = "Pinned Panda AMSI x64 (offline Authenticode; current revocation not checked)"


def panda_evidence_matches(evidence):
    return (
        type(evidence) is dict
        and type(evidence.get("authenticode")) is int
        and evidence["authenticode"] == 0
        and evidence.get("microsoft_root") is True
        and evidence.get("organization") == "Microsoft Corporation"
        and evidence.get("publisher") == PANDA_PUBLISHER
        and evidence.get("cache_only") is True
        and evidence.get("sha256") == PANDA_SHA256
    )


def _panda_registration():
    import winreg

    flags = winreg.KEY_READ | winreg.KEY_WOW64_64KEY
    provider = r"SOFTWARE\Microsoft\AMSI\Providers" + "\\" + PANDA_CLSID
    server = r"SOFTWARE\Classes\CLSID" + "\\" + PANDA_CLSID + r"\InprocServer32"
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, provider, 0, flags), \
                winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, server, 0, flags) as key:
            path, kind = winreg.QueryValueEx(key, "")
            return (kind == winreg.REG_EXPAND_SZ and isinstance(path, str)
                    and path.casefold() == PANDA_PATH.casefold())
    except OSError:
        return False


def verify_pinned_panda(path, verify_file):
    # This package is pinned to one machine registration and one complete PE.
    # Comparison occurs before normalizing anything or invoking the trust API.
    if str(path).casefold() != PANDA_PATH.casefold() or not PureWindowsPath(path).is_absolute():
        raise ValueError("PANDA_TRUST_HOLD unexpected external module path")
    if not _panda_registration():
        raise ValueError("PANDA_TRUST_HOLD expected native machine registration absent")
    evidence = verify_file(Path(path))
    if not panda_evidence_matches(evidence):
        raise ValueError("PANDA_TRUST_HOLD file hash or pinned signer differs")
    if not _panda_registration():
        raise ValueError("PANDA_TRUST_HOLD machine registration changed during verification")
    return PANDA_ORIGIN, evidence

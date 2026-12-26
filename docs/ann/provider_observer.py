"""Portable observer boundary. No provider transport, native loading or admission."""
import hardware_governor as h
import local_registration as reg
import navigator as n
import pilot_qualification as pilot

SCHEMA = "BCE-ANN-PROVIDER-OBSERVER-1"


def requirements(snapshot):
    """Report what was actually observed, never manufacture an engine sample."""
    row = snapshot["roles"][snapshot["selected_role"]]
    artifact = snapshot["runtime"]
    witness = artifact.get("process", {})
    matched = (witness.get("status") == "PROCESS_IMAGE_FILE_MATCH"
               and h.digest(witness.get("process_sha256")))
    return dict(schema=SCHEMA, protocol=pilot.OBSERVER, provider="LOCAL_GGUF",
                status="HOLD_NO_AUTHENTICATED_OBSERVER", authority=False,
                model_identity=row["status"], runtime_artifact=artifact["status"],
                process_identity="IMAGE_FILE_MATCH_ONLY" if matched else witness.get("status", "NOT_REQUESTED"),
                loaded_modules="NOT_VERIFIED", abi="HOLD_UNVERIFIED_PROVIDER_ABI",
                capabilities="HOLD_UNVERIFIED_PROVIDER_CAPABILITIES",
                engine_budget="HOLD_NO_AUTHENTICATED_ENGINE_BUDGET",
                lifecycle="HOLD_NO_AUTHENTICATED_RESIDENCY_PROOF",
                required=["trusted_adapter_and_loaded_dependencies", "protocol_and_native_abi",
                          "live_process_and_session_binding", "exact_route_strategy_and_workload",
                          "fresh_real_allocator_budget", "empty_single_resident_lifecycle"],
                reservation="NOT_CREATED", real_dispatches=0, neural_inference="NOT_RUN")


def assess_candidate(snapshot, route, binding, observation):
    """In-process future adapter seam; contract checks only, no JSON-to-admission API.

    A snapshot (even an exported one) is not proof of freshness/authenticity.
    A qualified adapter must re-establish identities, witness, and source custody
    independently, immediately before any separately authorized reservation.
    """
    try:
        h.require(snapshot.get("schema")==reg.SCHEMA and snapshot.get("authority") is False
                  and snapshot["status"]=="HOLD_REAL_PROVIDER_NOT_QUALIFIED"
                  and snapshot["governor"]=="HOLD_NO_ROUTE"
                  and set(snapshot["roles"])==set(h.ROLES)
                  and all(r["status"]=="MODEL_IDENTIFIED" for r in snapshot["roles"].values()),
                  "HOLD_REGISTRATION")
        h.require(type(route) is h.Route and route.admitted is False, "HOLD_ROUTE_NOT_CANDIDATE")
        row = snapshot["roles"][snapshot["selected_role"]]
        runtime = snapshot["runtime"]
        witness = runtime["process"]
        h.require(row["status"]=="MODEL_IDENTIFIED" and runtime["status"]=="NATIVE_HEADER_MATCH"
                  and witness["status"]=="PROCESS_IMAGE_FILE_MATCH"
                  and h.digest(witness.get("process_sha256")), "HOLD_PROCESS_OR_MODEL_IDENTITY")
        selection = snapshot["selection"]
        selected = n.select_request(snapshot["mode"].lower(), **selection)
        h.require(selected == snapshot["selected_role"] == route.role, "HOLD_SELECTED_ROLE")
        if snapshot["mode"]=="MANUAL":
            h.require(route.name == selection["route"], "HOLD_MANUAL_ROUTE")
        if snapshot["mode"]=="HYBRID":
            h.require(route.name in h.route_allowlist(selection["allowed_routes"]), "HOLD_HYBRID_ROUTE")
        exact = dict(model_sha256=row["model_sha256"], map_sha256=row["map_sha256"],
                     runtime_sha256=runtime["runtime_sha256"], hardware_sha256=row["hardware_sha256"],
                     volume_sha256=row["model_volume_sha256"], architecture=row["architecture"],
                     process_sha256=witness["process_sha256"], role=selected, **snapshot["workload"])
        h.require(all(binding.get(k)==v for k,v in exact.items()), "HOLD_REGISTRATION_BINDING")
        # Existing validator additionally checks route/schedule, adapter, session,
        # ABI, live-budget origin, <=2s freshness, EMPTY lifecycle and fit.
        return pilot.assess_engine_observation(binding, route, observation)
    except (ValueError, KeyError, TypeError, AttributeError, OSError):
        return dict(status="HOLD_REGISTRATION_OBSERVATION", authority=False, real_dispatches=0)

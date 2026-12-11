"""Pure reference policy for BCE SDM. No filesystem/network/process effects.
Not a trusted runtime, downloader or installer. All facts are adapter inputs.
"""
from dataclasses import dataclass
from enum import Enum
import re

class Action(str, Enum):
    HOLD = 'HOLD'
    READY = 'READY_FOR_EXISTING_INSTALLER'
    REPAIR_LOCAL = 'OFFER_VERIFIED_LOCAL_REPAIR'
    OFFER_DOWNLOAD = 'OFFER_DOWNLOAD'
    DOWNLOAD = 'DOWNLOAD_ONCE_TO_STAGING'
    OFFER_INSTALL = 'OFFER_INSTALL'
    INSTALL = 'INSTALL_ONCE_WITH_NORMAL_UAC'
    REBOOT = 'WAIT_FOR_USER_REBOOT'
    REPROBE = 'REPROBE'

@dataclass(frozen=True)
class Package:
    package_id: str
    url: str
    sha256: str
    size: int
    version: str
    publisher: str
    architecture: str = 'x64'
    admitted: bool = False

@dataclass(frozen=True)
class Observation:
    supported_windows: bool = False
    native_x64: bool = False
    outer_digest_verified: bool = False
    os_components_ok: bool = False
    app_payload_ok: bool = False
    embedded_python_ok: bool = False
    engine_ok: bool = False
    browser_available: bool = False
    local_recovery_verified: bool = False
    # Only a separate, owner-admitted profile can use a central VC runtime.
    qualified_central_profile: bool = False
    exact_vc_failure: bool = False
    vc_installed_sufficient: bool = False
    cache_present: bool = False
    cache_sha256: str = ''
    cache_size: int = 0
    cache_publisher_valid: bool = False
    cache_version_matches: bool = False
    cache_architecture_matches: bool = False
    cache_private_regular: bool = False
    network_allowed: bool = False
    download_consent: str = ''
    install_consent: str = ''
    download_attempted: bool = False
    install_attempted: bool = False
    effect_uncertain: bool = False
    restart_pending: bool = False
    install_exit: int | None = None

@dataclass(frozen=True)
class Decision:
    action: Action
    reason: str
    package_id: str = ''

# Future catalog entries must be release-pinned, not a mutable 'latest' URL.
# URLs are exact owner-reviewed artifacts. No package is admitted by this prototype.
def catalog_ok(p):
    return (isinstance(p, Package) and p.admitted and p.package_id == 'vc14-x64'
        and re.fullmatch(r'https://download\.visualstudio\.microsoft\.com/download/pr/[^\s?#]+/[^\s?#]+/VC_redist\.x64\.exe', p.url, re.I) is not None
        and re.fullmatch('[a-f0-9]{64}', p.sha256) is not None
        and type(p.size) is int and 0 < p.size <= 64*1024*1024
        and re.fullmatch(r'14\.\d+\.\d+\.\d+', p.version) is not None
        and p.publisher == 'Microsoft Corporation' and p.architecture == 'x64')

def consent_key(p, kind):
    # The real adapter must bind an interactive, one-use consent to the actual
    # current action, release, version, bytes and nonce. This is only a fixture key.
    return f'{kind}:{p.package_id}:{p.version}:{p.sha256}:{p.size}'

def decide(o: Observation, p: Package | None = None) -> Decision:
    def d(a, r): return Decision(a, r, p.package_id if isinstance(p, Package) else '')
    if o.effect_uncertain: return d(Action.HOLD, 'reconcile prior action; no replay')
    if not (o.supported_windows and o.native_x64): return d(Action.HOLD, 'unsupported platform; no fallback download')
    if not o.outer_digest_verified: return d(Action.HOLD, 'verify trusted release digest before executing payload')
    if not o.os_components_ok: return d(Action.HOLD, 'Windows component repair through supported OS servicing only')
    if not o.browser_available: return d(Action.HOLD, 'local browser required; no automatic browser installation')
    if o.restart_pending or o.install_exit in (1641,3010): return d(Action.REBOOT, 'restart is user controlled; no auto reboot')
    if o.install_exit is not None:
        if not o.install_attempted: return d(Action.HOLD, 'unbound installation result')
        if o.install_exit == 0: return d(Action.REPROBE, 'success exit is not dependency proof')
        return d(Action.HOLD, 'installation failed or was cancelled; no retry')
    if o.app_payload_ok and o.embedded_python_ok and o.engine_ok:
        return d(Action.READY, 'offline preflight passed; existing lifecycle checks still mandatory')
    if not o.app_payload_ok or not o.embedded_python_ok:
        if o.local_recovery_verified:
            return d(Action.REPAIR_LOCAL, 'stage exact original app-local bytes, reverify complete manifest; never mutate workspace')
        return d(Action.HOLD, 'recover exact BCE release from trusted kit; central CRT cannot cure corrupt or missing local Python')
    if o.local_recovery_verified: return d(Action.REPAIR_LOCAL, 'prefer exact local kit; reprobe before launch')
    if not (o.qualified_central_profile and o.exact_vc_failure):
        return d(Action.HOLD, 'unclassified failure or static R2 profile; do not install unrelated runtime')
    if o.vc_installed_sufficient: return d(Action.HOLD, 'runtime already sufficient; diagnose failure, no downgrade')
    if not catalog_ok(p): return d(Action.HOLD, 'no qualified pinned official package')
    if o.install_attempted: return d(Action.HOLD, 'reconcile installation before any further effect')
    if o.cache_present:
        if not (o.cache_sha256 == p.sha256 and o.cache_size == p.size and o.cache_publisher_valid
                and o.cache_version_matches and o.cache_architecture_matches and o.cache_private_regular):
            return d(Action.HOLD, 'cached installer failed identity or trust; no execute or automatic replacement')
        if o.install_consent != consent_key(p, 'install'):
            return d(Action.OFFER_INSTALL, 'verified local installer; explain system-wide effect and UAC')
        return d(Action.INSTALL, 'fresh exact-package consent; normal UAC, no forced restart')
    if o.download_attempted: return d(Action.HOLD, 'download did not produce verified cache; no retry')
    if not o.network_allowed or o.download_consent != consent_key(p, 'download'):
        return d(Action.OFFER_DOWNLOAD, 'show exact URL/version/size; ask for explicit network consent; no network yet')
    return d(Action.DOWNLOAD, 'one approved download to private staging, then verify and request separate install consent')

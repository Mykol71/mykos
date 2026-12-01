"""Publish only fields owned by the core monitoring collectors."""
DETAIL_FIELDS = frozenset((
    'container', 'image', 'os_type', 'os_version', 'os_codename', 'desktop',
    'persistent_storage', 'network_isolated', 'desktop_host', 'running',
    'started_at', 'ips', 'vpn',
))
EXTENDED_FIELDS = frozenset((
    'container', 'running', 'ipv4', 'interface', 'networks', 'eth1_ip',
    'started_at_epoch', 'resources', 'vpn_topology', 'vpn',
))


def public_fields(value, allowed=DETAIL_FIELDS | EXTENDED_FIELDS):
    if not isinstance(value, dict):
        return value
    return {key: item for key, item in value.items() if key in allowed}


def details(payload):
    return {**payload, 'details': {key: public_fields(value, DETAIL_FIELDS)
            for key, value in payload.get('details', {}).items()}}


def extended(payload):
    return {**payload, 'nodes': {key: public_fields(value, EXTENDED_FIELDS)
            for key, value in payload.get('nodes', {}).items()}}

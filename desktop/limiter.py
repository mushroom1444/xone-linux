"""Generate a stereo-linked, zero-lookahead sample peak limiter for PipeWire."""
import re


def add_limiter(cfg):
    gain = 10 ** (6 / 20)
    ceiling = 10 ** (-1 / 20)
    # Both ears use the same multiplier to preserve directional level ratios.
    # gain * sample / max(1, max(abs(L), abs(R)) * gain / ceiling)
    nodes = []
    links = []

    def node(name, label, controls=''):
        control = ' control = { ' + controls + ' }' if controls else ''
        nodes.append(f'{{ type = builtin label = {label} name = {name}{control} }}')

    def link(src, dst, port='In'):
        links.append(f'{{ output = "{src}:Out" input = "{dst}:{port}" }}')

    node('peak', 'max')
    node('relative', 'linear', f'Mult = {1 / ceiling:.10f}')
    node('bound', 'clamp', 'Min = 1.0 Max = 1000000.0')
    node('reduction', 'recip')
    link('peak', 'relative')
    link('relative', 'bound')
    link('bound', 'reduction')
    for i, ear in enumerate('LR', 1):
        node('boost'+ear, 'linear', f'Mult = {gain:.10f}')
        node('level'+ear, 'abs')
        node('limit'+ear, 'mult')
        link('mix'+ear, 'boost'+ear)
        link('boost'+ear, 'level'+ear)
        link('level'+ear, 'peak', f'In {i}')
        link('boost'+ear, 'limit'+ear, 'In 1')
        link('reduction', 'limit'+ear, 'In 2')

    for section, entries in [('nodes', nodes), ('links', links)]:
        pattern = rf'\b{section}\s*=\s*\['
        if len(re.findall(pattern, cfg)) != 1:
            raise ValueError(f'Unexpected PipeWire {section}')
        cfg = re.sub(pattern, lambda m: m[0] + ''.join('\n                    '+e for e in entries), cfg)
    cfg, count = re.subn(r'outputs\s*=\s*\[\s*"mixL:Out"\s+"mixR:Out"\s*\]',
                         'outputs = [ "limitL:Out" "limitR:Out" ]', cfg)
    if count != 1:
        raise ValueError('Unexpected PipeWire stereo outputs')
    return cfg

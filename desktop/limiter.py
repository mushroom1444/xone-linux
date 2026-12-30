"""Shared post-mix tone correction and stereo-linked limiting for PipeWire."""
import re


def add_limiter(cfg):
    gain = 10 ** (6 / 20)
    ceiling = 10 ** (-1 / 20)
    # Both ears use the same multiplier to preserve directional level ratios.
    # Instantaneous protection remains active while the release filter catches up.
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
    # Cascaded max(x, delayed x) doubles the peak window at each stage.
    # Delays exist only in the detector. No audio lookahead or crossfeed.
    held = 'bound'
    for i in range(9):
        delay = f'delay{i}'
        peak = f'hold{i}'
        duration = (1 << i) / 48000
        nodes.append(f'{{ type = builtin label = delay name = {delay} '
                     f'config = {{ "max-delay" = 0.01 }} '
                     f'control = {{ "Delay (s)" = {duration:.12f} }} }}')
        node(peak, 'max')
        link(held, delay)
        link(held, peak, 'In 1')
        link(delay, peak, 'In 2')
        held = peak
    node('recovery', 'bq_lowpass', 'Freq = 115 Q = 0.5')
    node('protected', 'max')
    link(held, 'recovery')
    link('bound', 'protected', 'In 1')
    link('recovery', 'protected', 'In 2')
    link('protected', 'reduction')
    for i, ear in enumerate('LR', 1):
        node('boost'+ear, 'linear', f'Mult = {gain:.10f}')
        node('level'+ear, 'abs')
        node('limit'+ear, 'mult')
        # Identical linear filters preserve interaural transfer ratios.
        node('bass'+ear, 'bq_lowshelf', 'Freq = 185 Q = 0.707 Gain = 4.5')
        node('mid'+ear, 'bq_peaking', 'Freq = 480 Q = 1.0 Gain = -1.2')
        node('air'+ear, 'bq_highshelf', 'Freq = 11000 Q = 0.707 Gain = -1.5')
        link('mix'+ear, 'bass'+ear)
        link('bass'+ear, 'mid'+ear)
        link('mid'+ear, 'air'+ear)
        link('air'+ear, 'boost'+ear)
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

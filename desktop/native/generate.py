from pathlib import Path
folder=Path.cwd()
card='alsa_card.usb-MediaTek_Inc._XBOX_ACC_000000000-00'
prefix='alsa_output.'+card.split('.',1)[1]+'.'
rules=f'''monitor.alsa.rules = [
 {{ matches = [ {{ device.name = "{card}" }} ]
   actions = {{ update-props = {{
       device.profile-set = "{Path.home()}/.config/wireplumber/xbox.conf"
       device.description = "Xbox Wireless Headset"
       api.alsa.use-ucm = false
   }} }}
 }}
'''
rules+=f''' {{ matches = [ {{ device.vendor.id = "0x045e" device.product.id = "0x0b32" api.alsa.card.name = "Microsoft Xbox Headset" }} ]
   actions = {{ update-props = {{
       device.name = "alsa_card.xboxusb"
       device.profile-set = "{Path.home()}/.config/wireplumber/xbox.conf"
       device.description = "Xbox Headset (USB Cable)"
       device.icon-name = "audio-headset"
       api.alsa.use-ucm = false
   }} }}
 }}
'''
lua='local graphs = {}\n'
for mode in ['xbox51','xbox71']:
 rules+=f''' {{ matches = [ {{ node.name = "{prefix}{mode}" }} ]
   actions = {{ update-props = {{
      media.class = "Audio/Sink/Internal"
      node.name = "{mode}.hardware"
      priority.session = 1
   }} }}
 }}
'''
 rules+=f''' {{ matches = [ {{ node.name = "alsa_output.xboxusb.{mode}" }} ]
   actions = {{ update-props = {{
      media.class = "Audio/Sink/Internal"
      node.name = "{mode}usb.hardware"
      priority.session = 1
   }} }}
 }}
'''
 content=(folder/f'{mode}.conf').read_text()
 args=content.split('name = libpipewire-module-filter-chain')[1].split('args = ',1)[1].rsplit('}',1)[0].strip()
 args=args.replace(prefix+'stereo-fallback',mode+'.hardware').replace('capture.props = {','''capture.props = {
                node.virtual = false
                device.id = @CARD@
                card.profile.device = @PROFILE@
                device.routes = 1
                priority.session = 1009
                device.icon-name = "audio-headset"
                device.profile.name = "'''+mode+'''"''').replace('playback.props = {','''playback.props = {
                media.class = "Stream/Output/Audio/Internal"''')
 lua+='graphs["'+mode+'.hardware"] = [==['+args+']==]\n'
 usb=args.replace(mode,mode+'usb').replace(mode+'usb.wav',mode+'.wav').replace('Xbox Headset Virtual','Xbox Headset (USB Cable) Virtual')
 lua+='graphs["'+mode+'usb.hardware"] = [==['+usb+']==]\n'
rules+=''' ]
wireplumber.components = [
 { name = xbox-surround.lua, type = script/lua, provides = custom.xbox-surround }
]
wireplumber.profiles = { main = { custom.xbox-surround = required } }
'''
lua+='''
local modules = {}
local log = Log.open_topic("s-xbox")
log:debug("Xbox module loaded")
om = ObjectManager { Interest { type = "node",
    Constraint { "node.name", "#", "xbox*", type = "pw" }
} }
om:connect("object-added", function (_, node)
    local p = node.properties
    log:debug("Xbox found " .. tostring(p["node.name"]))
    local config = graphs[p["node.name"]]
    if not config then return end
    local card = tonumber(p["device.id"])
    local profile = tonumber(p["card.profile.device"])
    if not card or not profile then return end
    config = config:gsub("@CARD@", tostring(card)):gsub("@PROFILE@", tostring(profile))
    modules[node.id] = LocalModule("libpipewire-module-filter-chain", config, {})
end)
om:connect("object-removed", function (_, node)
    modules[node.id] = nil
end)
om:activate()
'''
(folder/'90-xbox.conf').write_text(rules)
(folder/'xbox-surround.lua').write_text(lua)

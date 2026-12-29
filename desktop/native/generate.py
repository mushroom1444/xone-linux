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

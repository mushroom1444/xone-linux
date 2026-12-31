import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as Popup from 'resource:///org/gnome/shell/ui/popupMenu.js';
import {QuickMenuToggle, SystemIndicator} from 'resource:///org/gnome/shell/ui/quickSettings.js';
import {getMixerControl} from 'resource:///org/gnome/shell/ui/status/volume.js';

const modes = [
    ['Stereo', 'alsa_output.usb-MediaTek_Inc._XBOX_ACC_000000000-00.stereo-fallback'],
    ['Virtual 5.1', 'xbox51'], ['Virtual 7.1', 'xbox71'],
];
export default class XboxWireless extends Extension {
    enable() {
        this.indicator = new SystemIndicator();
        const t = this.tile = new QuickMenuToggle({
            title: 'Xbox Wireless', iconName: 'audio-headset-symbolic',
            toggleMode: false, menuEnabled: true,
        });
        t.connect('clicked', () => t.menu.open());
        t.menu.setHeader('audio-headset-symbolic', 'Xbox Wireless Adapter');
        this.info = new Popup.PopupMenuItem('Checking adapter…', {reactive: false});
        t.menu.addMenuItem(this.info);
        this.rows = modes.map(([label],i) =>
            t.menu.addAction(label, () => this.run(['/usr/bin/python3',GLib.get_user_data_dir()+'/xbox-wireless/mode.py',String(i)])));
        t.menu.addMenuItem(new Popup.PopupSeparatorMenuItem());
        const sound = () => this.run(['/usr/bin/gnome-control-center', 'sound']);
        const channelMenu = parent => {
            const item = new Popup.PopupSubMenuMenuItem('Initial channel');
            parent.addMenuItem(item);
            item.choices = [];
            for (const n of [0,1,6,11,36,40,44,48,149,153,157,161,165]) {
                const label = n ? n+'  ·  '+(n < 14 ? '2.4 GHz' : '5 GHz') : 'Automatic';
                const row = item.menu.addAction(label, () => {
                    if (this.port && this.initial !== n)
                        this.run(['/usr/bin/gnome-terminal','--','/usr/bin/bash',
                            GLib.get_user_data_dir()+'/xbox-wireless/radio.sh', String(n)]);
                });
                item.choices.push([n,row]);
            }
            return item;
        };
        this.channel = channelMenu(t.menu);
        const pair = () => {
            if (this.port)
                this.run(['/usr/bin/gnome-terminal','--','/usr/bin/bash',this.path+'/pair.sh',this.port]);
        };
        this.pair = t.menu.addAction('Pair new device…', pair);
        t.menu.addAction('Sound Settings', sound);
        this.indicator.quickSettingsItems.push(t);
        const quick = Main.panel.statusArea.quickSettings;
        quick.addExternalIndicator(this.indicator);
        this.mixer = getMixerControl();
        this.handlers = ['default-sink-changed','stream-added','stream-removed'].map(
            signal => this.mixer.connect(signal, () => this.audio()));
        this.popup = quick.menu;
        this.opened = this.popup.connect('open-state-changed', (_, open) => {
            if (open) this.refresh();
        });
        this.watchMenu = () => {
            if (this.timer) GLib.Source.remove(this.timer);
            this.timer = 0;
            if (t.menu.isOpen || this.wifiMenu?.isOpen) {
                this.refresh();
                this.timer = GLib.timeout_add_seconds(GLib.PRIORITY_DEFAULT, 4, () => {
                    this.refresh();
                    return GLib.SOURCE_CONTINUE;
                });
            }
        };
        t.menu.connect('open-state-changed', this.watchMenu);
        // GNOME 51 exposes the wireless menu on a private Shell object.
        // Leave the standalone tile operational if the network UI is absent.
        const menu = quick._network?._wirelessToggle?.menu;
        if (menu?.addMenuItem) {
            const section = new Popup.PopupMenuSection();
            section.actor.hide();
            section.addMenuItem(new Popup.PopupSeparatorMenuItem('Xbox Wireless Adapter'));
            this.wifiInfo = new Popup.PopupMenuItem('Checking adapter…', {reactive: false});
            section.addMenuItem(this.wifiInfo);
            this.wifiChannel = channelMenu(section);
            this.wifiPair = section.addAction('Pair new device…', pair);
            section.addAction('Sound Settings', sound);
            menu.addMenuItem(section);
            this.wifiSection = section;
            this.wifiMenu = menu;
            this.wifiOpened = menu.connect('open-state-changed', this.watchMenu);
        }
        this.refresh();
    }
    run(argv) {
        Main.panel.statusArea.quickSettings.menu.close();
        try {
            const p = Gio.Subprocess.new(argv, Gio.SubprocessFlags.NONE);
            p.wait_check_async(null, (obj, res) => {
                try { obj.wait_check_finish(res); }
                catch (e) { Main.notifyError('Xbox Wireless', e.message); }
            });
        } catch (e) { Main.notifyError('Xbox Wireless', e.message); }
    }
    audio() {
        const sinks = this.mixer.get_sinks().map(s => s.get_name());
        const current = this.mixer.get_default_sink()?.get_name();
        const usb = ['alsa_output.xboxusb.stereo-fallback', 'xbox51usb', 'xbox71usb'];
        const wired = usb.includes(current) || (usb.some(n => sinks.includes(n)) &&
            !modes.some(m => sinks.includes(m[1])));
        const names = wired ? usb : modes.map(m => m[1]);
        const connected = names.some(n => sinks.includes(n));
        this.tile.title = wired ? 'Xbox USB' : 'Xbox Wireless';
        this.tile.checked = connected;
        this.tile.subtitle = connected ? modes[names.indexOf(current)]?.[0] ?? 'Connected' : 'Headset offline';
        this.rows.forEach((row,i) => {
            row.setSensitive(connected);
            row.setOrnament(current === names[i] ? Popup.Ornament.DOT : Popup.Ornament.NONE);
        });
    }
    refresh() {
        this.audio();
        const tile = this.tile;
        const p = Gio.Subprocess.new(['/usr/bin/python3', this.path+'/status.py'], Gio.SubprocessFlags.STDOUT_PIPE);
        p.communicate_utf8_async(null,null,(obj,res) => {
            if (this.tile !== tile) return;
            try {
                const s = JSON.parse(obj.communicate_utf8_finish(res)[1]);
                this.port = s.port;
                this.initial = Number(s.channel) || 0;
                for (const item of [this.channel,this.wifiChannel]) {
                    for (const [n,row] of item?.choices ?? [])
                        row.setOrnament(this.initial === n ? Popup.Ornament.DOT : Popup.Ornament.NONE);
                }
                this.info.label.text = s.port ? [s.clients, s.battery && 'Battery '+s.battery.toLowerCase()].filter(Boolean).join('   ·   ') || 'Adapter connected' : 'Adapter disconnected';
                this.pair.setSensitive(Boolean(s.port) && !s.pairing);
                this.pair.label.text = s.pairing ? 'Pairing…' : 'Pair new device…';
                this.channel.label.text = 'Initial channel   ·   '+s.channel+'…';
                this.channel.setSensitive(Boolean(s.port));
                if (this.wifiSection) {
                    const band = Number(s.channel) > 14 ? '5 GHz' : '2.4 GHz';
                    const channel = Number(s.channel) ? s.channel+' · '+band : 'Automatic';
                    this.wifiInfo.label.text = this.info.label.text;
                    this.wifiChannel.label.text = 'Initial channel   ·   '+channel+'…';
                    this.wifiPair.label.text = this.pair.label.text;
                    this.wifiPair.setSensitive(Boolean(s.port) && !s.pairing);
                    this.wifiSection.actor.visible = Boolean(s.port);
                }
            } catch (e) { this.info.label.text = 'Adapter status unavailable'; }
        });
    }
    disable() {
        this.popup.disconnect(this.opened);
        if (this.wifiMenu) {
            this.wifiMenu.disconnect(this.wifiOpened);
            this.wifiSection.destroy();
            this.wifiMenu = this.wifiSection = this.wifiInfo = null;
            this.wifiChannel = this.wifiPair = null;
        }
        this.watchMenu = null;
        for (const id of this.handlers) this.mixer.disconnect(id);
        if (this.timer) GLib.Source.remove(this.timer);
        this.timer = 0;
        this.tile.destroy();
        this.tile = null;
        this.indicator.destroy();
        this.indicator = this.popup = this.mixer = this.rows = this.info = this.pair = this.channel = null;
    }
}

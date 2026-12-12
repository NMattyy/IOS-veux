#!/usr/bin/env python3
"""Apply the VEUX bring-up changes to an iOS root made by tools/mkiosroot.sh.

  sudo veux-root-tweaks.py [--system-apps] [--torch LIBVEUXTORCH] [--gputest VEUXGPUTEST]
                          [--arcturus VEUX_ARCTURUS_CP] [--veuxsh VEUXSH] [--audio VEUXAUDIO_DRIVER]
                          [--bluetool VEUXBLUETOOL] MOUNTED_ROOT

MOUNTED_ROOT is the HFS+ image mounted read-write (Linux: run
`fsck.hfsplus -fy` on the image, then `mount -t hfsplus -o loop,force`).
Run as root (it writes root/mobile owned files). Idempotent. This is what
turned the plain mkiosroot.sh output into the images that reach the home
screen (image versions v8-v14 in abujcec/ios-port-veux NOTES.md):

  launchd.plist   _PanicOnCrash -> _PanicOnCrasX (a crashing daemon must not
                  panic the system); CommCenter jobs removed (no baseband: it
                  crash-loops and Setup blocks on its CoreTelephony XPC);
                  bluetoothd KeepAlive true (the kernel's Bluetooth service
                  appears a minute after it first looks)
  containers      /private/var/containers/{Bundle,Data/System,Shared/SystemGroup,Temp}
                  (on iOS they live on the data volume)
  migration       LastSystemVersion so DataMigration does not run for an hour
                  on every boot
  audio           VirtualAudio HAL plug-in disabled (mediaserverd crash with no audio
                  device at all); with --audio DIR instead: VeuxAudio.driver
                  (userland/veuxaudio: the iPhone X's "Speaker", "Hawking" and
                  "Actuator") put in /System/Library/Audio/Plug-Ins/HAL and
                  VirtualAudio left on, so iOS plays its haptics on the Actuator
                  (-> /dev/veux-haptic -> the AW8624 motor)
  MediaToolbox    StartRecorderServer=false (camera filter prewarm calls a
                  NULL OpenGL function without a GPU -> mediaserverd crash loop)
  SpringBoard     BKNoWatchdogs (one slow CPU path, no scene-create watchdog
                  kills), no cloud-configuration UI
  Setup           skipped: SetupDone, SetupFinishedAllSteps, SetupVersion 11,
                  mini-buddy flags off
  system apps     only with --system-apps: the removable system apps (Calendar, Notes, Weather, Clock...)
                  moved from /private/var/staged_system_apps to /Applications,
                  owned root:wheel: data migration would install them, but
                  it is skipped (above), so they never appeared
  torch           only with --torch FILE: libveuxtorch.dylib (userland/veuxtorch) put in
                  /usr/lib/veux and loaded into SpringBoard (DYLD_INSERT_LIBRARIES in its
                  launchd job): Control Center's flashlight lights the kernel's torch.
  gputest         only with --gputest FILE: veuxgputest (userland/veuxgputest) in
                  /usr/local/bin, run once at boot by a launchd job, output on
                  /dev/console (the kernel log): one command buffer from a program
                  through the kernel's VeuxGPU service.
                  Needs a kernel that answers dyld's AMFI policy call (patch 0041) and
                  the boot image made with mkpayload.py --flashlight
  arcturus        only with --arcturus FILE: veux-arcturus-cp (userland/veuxarcturus: HakiOS's Arcturus
                  engine with the Adreno 619's tables) in /usr/local/bin, run once at boot like
                  gputest, output on /dev/null (boot-arg veuxnull keeps it)
  veuxsh          only with --veuxsh FILE: the USB command server (userland/veuxsh) in /usr/local/bin,
                  a root daemon kept alive; it listens on 192.168.7.2:5142 only with boot-arg veuxsh=1
  bluetool        only with --bluetool FILE: veuxbluetool (userland/veuxbluetool) as /usr/sbin/BlueTool,
                  Apple's kept as /usr/sbin/BlueTool.apple: bluetoothd's boot/init scripts answered as
                  done (Apple's are for Broadcom chips; the kernel has already started the WCN3990)
  activation      mobileactivationd data ark seeded; the actual Activated state
                  comes from its Hactivation branch, selected by the /chosen
                  security-status properties in tools/mkadt.py
"""
import glob, os, plistlib, shutil, sys

BUILD, VERSION = '20H392', '16.7.16'
MOBILE = 501


def load(path):
    with open(path, 'rb') as f:
        return plistlib.load(f)


def save(path, data, uid, gid, mode, fmt=plistlib.FMT_BINARY):
    with open(path, 'wb') as f:
        plistlib.dump(data, f, fmt=fmt)
    os.chown(path, uid, gid)
    os.chmod(path, mode)


def merge_pref(root, name, values):
    """Merge keys into /var/mobile/Library/Preferences/NAME.plist (mobile, 0600)."""
    path = os.path.join(root, 'private/var/mobile/Library/Preferences', name + '.plist')
    data = load(path) if os.path.exists(path) else {}
    data.update(values)
    save(path, data, MOBILE, MOBILE, 0o600)
    print('pref', name, sorted(values))


def launchd(root):
    path = os.path.join(root, 'System/Library/xpc/launchd.plist')
    st = os.stat(path)
    plist = load(path)
    jobs = plist['LaunchDaemons']
    renamed = 0
    for job in jobs.values():
        if '_PanicOnCrash' in job:
            job['_PanicOnCrasX'] = job.pop('_PanicOnCrash')
            renamed += 1
    removed = [k for k, j in jobs.items() if j.get('Label') == 'com.apple.CommCenter']
    for k in removed:
        del jobs[k]
    # bluetoothd: KeepAlive {SuccessfulExit: false} on iOS, so when it finds no service "bluetooth" ("No bluetooth on
    # this device", exit 0) launchd never starts it again, and Settings' Bluetooth page waits for it for ever (k49,
    # 11/12/2026). Here the service appears only once the kernel has the controller's firmware running, a minute or
    # more after launchd: KeepAlive true, and launchd starts it again (every 10 s at most) until it finds it.
    bt = [j for j in jobs.values() if j.get('Label') == 'com.apple.bluetoothd']
    for job in bt:
        job['KeepAlive'] = True
    save(path, plist, st.st_uid, st.st_gid, st.st_mode & 0o7777)
    print(f'launchd.plist: {renamed} _PanicOnCrash renamed, {len(removed)} CommCenter jobs removed, '
          f'bluetoothd kept alive ({len(bt)} job)')


def containers(root):
    base = os.path.join(root, 'private/var/containers')
    for sub, uid in (('Bundle', 33), ('Data/System', 0), ('Shared/SystemGroup', 0), ('Temp', 0)):
        d = os.path.join(base, sub)
        if not os.path.isdir(d):
            os.makedirs(d)
            os.chown(d, uid, uid)
            os.chmod(d, 0o755)
            print('mkdir', d)


def find_container(root, kind, identifier):
    for meta in glob.glob(os.path.join(root, 'private/var/containers', kind, '*',
                                       '.com.apple.mobile_container_manager.metadata.plist')):
        if load(meta).get('MCMMetadataIdentifier') == identifier:
            return os.path.dirname(meta)
    return None


def activation(root):
    c = find_container(root, 'Data/System', 'com.apple.mobileactivationd')
    if c is None:
        print('warning: no mobileactivationd system container in the image; skipped data ark')
        return
    d = os.path.join(c, 'Library/internal')
    os.makedirs(d, exist_ok=True)
    os.chown(d, MOBILE, MOBILE)
    os.chmod(d, 0o755)
    save(os.path.join(d, 'data_ark.plist'), {
        '-ActivationState': 'Activated', '-BrickState': False,
        '-BuildVersion': BUILD, '-ProductVersion': VERSION,
        '-DataMigrationCompleted': True, '-PreSydroDataMigrationCompleted': True,
    }, MOBILE, MOBILE, 0o600)
    print('data ark', d)


def audio(root, driver=None):
    src = os.path.join(root, 'Library/Audio/Plug-Ins/HAL/VirtualAudio.plugin')
    dst_dir = os.path.join(root, 'Library/Audio/Plug-Ins/HAL.disabled')
    if driver:
        hal = os.path.join(root, 'System/Library/Audio/Plug-Ins/HAL')
        os.makedirs(hal, exist_ok=True)
        dst = os.path.join(hal, os.path.basename(driver.rstrip('/')))
        if os.path.exists(dst):
            shutil.rmtree(dst)
        shutil.copytree(driver, dst)
        for d, dirs, files in os.walk(dst):
            os.chown(d, 0, 0)
            os.chmod(d, 0o755)
            for f in files:
                os.chown(os.path.join(d, f), 0, 0)
                os.chmod(os.path.join(d, f), 0o755 if f == 'VeuxAudio' else 0o644)
        disabled = os.path.join(dst_dir, 'VirtualAudio.plugin')
        if os.path.exists(disabled) and not os.path.exists(src):
            shutil.move(disabled, os.path.dirname(src))
        print(f'audio: {os.path.basename(dst)} installed, VirtualAudio left on')
    elif os.path.exists(src):
        os.makedirs(dst_dir, exist_ok=True)
        shutil.move(src, dst_dir)
        print('VirtualAudio.plugin disabled')
    for conf in glob.glob(os.path.join(root, 'System/Library/Frameworks/MediaToolbox.framework/*/SubServerConfiguration.plist')):
        st = os.stat(conf)
        data = load(conf)
        data['StartRecorderServer'] = False
        save(conf, data, st.st_uid, st.st_gid, st.st_mode & 0o7777, plistlib.FMT_XML)
        print('StartRecorderServer off', os.path.relpath(conf, root))


def torch(root, dylib):
    d = os.path.join(root, 'usr/lib/veux')
    os.makedirs(d, exist_ok=True)
    dst = os.path.join(d, 'libveuxtorch.dylib')
    shutil.copyfile(dylib, dst)
    os.chown(dst, 0, 0)
    os.chmod(dst, 0o755)
    path = os.path.join(root, 'System/Library/xpc/launchd.plist')
    st = os.stat(path)
    plist = load(path)
    jobs = [j for j in plist['LaunchDaemons'].values() if j.get('Label') == 'com.apple.SpringBoard']
    for job in jobs:
        job.setdefault('EnvironmentVariables', {})['DYLD_INSERT_LIBRARIES'] = '/usr/lib/veux/libveuxtorch.dylib'
    save(path, plist, st.st_uid, st.st_gid, st.st_mode & 0o7777)
    print(f'torch: libveuxtorch.dylib installed, SpringBoard jobs changed: {len(jobs)}')


def gputest(root, binary, name='veuxgputest', label='com.veux.gputest'):
    d = os.path.join(root, 'usr/local/bin')
    os.makedirs(d, exist_ok=True)
    dst = os.path.join(d, name)
    shutil.copyfile(binary, dst)
    os.chown(dst, 0, 0)
    os.chmod(dst, 0o755)
    path = os.path.join(root, 'System/Library/xpc/launchd.plist')
    st = os.stat(path)
    plist = load(path)
    plist['LaunchDaemons'][f'/System/Library/LaunchDaemons/{label}.plist'] = {
        'Label': label,
        'ProgramArguments': ['/usr/local/bin/' + name],
        'RunAtLoad': True,
        'UserName': 'root',
        # /dev/null, not /dev/console: what goes to the console from a program does not reach the kept log (k49-k52,
        # 11/12/2026); the kernel copies writes to /dev/null of the programs named in boot-arg veuxnull into it.
        'StandardOutPath': '/dev/null',
        'StandardErrorPath': '/dev/null',
    }
    save(path, plist, st.st_uid, st.st_gid, st.st_mode & 0o7777)
    print(f'{name} installed, run once at boot (its output: veuxnull={name})')


def veuxsh(root, binary):
    """The USB command server (userland/veuxsh), as a root daemon kept alive; it only listens with boot-arg veuxsh=1."""
    d = os.path.join(root, 'usr/local/bin')
    os.makedirs(d, exist_ok=True)
    dst = os.path.join(d, 'veuxsh')
    shutil.copyfile(binary, dst)
    os.chown(dst, 0, 0)
    os.chmod(dst, 0o755)
    path = os.path.join(root, 'System/Library/xpc/launchd.plist')
    st = os.stat(path)
    plist = load(path)
    plist['LaunchDaemons']['/System/Library/LaunchDaemons/com.veux.sh.plist'] = {
        'Label': 'com.veux.sh',
        'ProgramArguments': ['/usr/local/bin/veuxsh'],
        'RunAtLoad': True,
        'KeepAlive': True,
        'UserName': 'root',
        'StandardOutPath': '/dev/null',
        'StandardErrorPath': '/dev/null',
    }
    save(path, plist, st.st_uid, st.st_gid, st.st_mode & 0o7777)
    print('veuxsh installed (listens on 192.168.7.2:5142 only with boot-arg veuxsh=1)')


def staged_apps(root):
    src = os.path.join(root, 'private/var/staged_system_apps')
    moved = 0
    for app in sorted(glob.glob(os.path.join(src, '*.app'))):
        dst = os.path.join(root, 'Applications', os.path.basename(app))
        if os.path.exists(dst):
            continue
        shutil.move(app, dst)
        for d, dirs, files in os.walk(dst):
            for n in [d] + [os.path.join(d, x) for x in dirs + files]:
                os.lchown(n, 0, 0)
        moved += 1
    print(f'staged system apps moved to /Applications: {moved}')


def bluetool(root, binary):
    """veuxbluetool in place of /usr/sbin/BlueTool (launchd's com.apple.BlueTool job runs that path)."""
    dst = os.path.join(root, 'usr/sbin/BlueTool')
    keep = dst + '.apple'
    if not os.path.exists(keep):
        os.rename(dst, keep)
    shutil.copyfile(binary, dst)
    os.chown(dst, 0, 0)
    os.chmod(dst, 0o755)
    print('BlueTool replaced by veuxbluetool (Apple\'s kept as BlueTool.apple)')


def main():
    args = sys.argv[1:]
    system_apps = '--system-apps' in args
    args = [a for a in args if a != '--system-apps']
    torch_lib = None
    if '--torch' in args:
        i = args.index('--torch')
        torch_lib = args[i + 1]
        del args[i:i + 2]
    audio_driver = None
    if '--audio' in args:
        i = args.index('--audio')
        audio_driver = args[i + 1]
        del args[i:i + 2]
    arcturus_bin = None
    if '--arcturus' in args:
        i = args.index('--arcturus')
        arcturus_bin = args[i + 1]
        del args[i:i + 2]
    veuxsh_bin = None
    if '--veuxsh' in args:
        i = args.index('--veuxsh')
        veuxsh_bin = args[i + 1]
        del args[i:i + 2]
    bluetool_bin = None
    if '--bluetool' in args:
        i = args.index('--bluetool')
        bluetool_bin = args[i + 1]
        del args[i:i + 2]
    gputest_bin = None
    if '--gputest' in args:
        i = args.index('--gputest')
        gputest_bin = args[i + 1]
        del args[i:i + 2]
    if len(args) != 1 or not os.path.isdir(os.path.join(args[0], 'System/Library/xpc')):
        sys.exit(__doc__)
    root = args[0]
    launchd(root)
    containers(root)
    activation(root)
    audio(root, audio_driver)
    if system_apps:
        staged_apps(root)
    if torch_lib:
        torch(root, torch_lib)
    if gputest_bin:
        gputest(root, gputest_bin)
    if arcturus_bin:
        gputest(root, arcturus_bin, 'veux-arcturus-cp', 'com.veux.arcturus-cp')
    if veuxsh_bin:
        veuxsh(root, veuxsh_bin)
    if bluetool_bin:
        bluetool(root, bluetool_bin)
    merge_pref(root, 'com.apple.migration', {
        'LastSystemVersion': BUILD,
        'DMUserDataDisposition': {'SyntheticDidUpgrade': False, 'buildVersion': BUILD}})
    merge_pref(root, 'com.apple.springboard', {
        'BKNoWatchdogs': True,
        'FBLaunchWatchdogExceptions': {'com.apple.purplebuddy': 100.0},
        'MCForceShowCloudConfigurationUI': False})
    merge_pref(root, 'com.apple.purplebuddy', {
        'SetupDone': True, 'SetupFinishedAllSteps': True, 'SetupVersion': 11,
        'daemonizeNeedsToRun': False})
    merge_pref(root, 'com.apple.purplebuddy.notbackedup', {
        k: False for k in ('ShouldRunDiagnosticsMiniBuddy', 'ShouldRunHSA2MiniBuddy',
                           'ShouldRunKeychainSyncMiniBuddy', 'ShouldRunMesaMiniBuddy',
                           'ShouldRunPaymentMiniBuddy', 'ShouldRunStandardMiniBuddy',
                           'SilentICDPUpgrade')})
    merge_pref(root, 'com.apple.managedconfiguration.notbackedup', {
        'LockdownActivationIndicatesCloudConfigurationAvailable': False})


if __name__ == '__main__':
    main()

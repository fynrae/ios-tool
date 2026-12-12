import os
import sys
import urllib.parse
from utils.utils import log, run_usb, push_usb, start_iproxy, stop_iproxy

PORT = 2222                              # iproxy's port
IPA_DIR = "/rootfs/private/var/mobile"   # where to put the IPA?

def main():
    if len(sys.argv) != 2:
        print("Usage: python install-ipa.py <path_to_ipa>")
        sys.exit(1)

    ipa_path = sys.argv[1]                      # the path to ipa file
    ipa_filename = os.path.basename(ipa_path)   # the name of ipa file

    iproxy = start_iproxy(PORT)
    if iproxy is None:
        return
    
    try:
        # push the ipa to phone
        returncode, _, _ = push_usb(ipa_path, f"{IPA_DIR}/{ipa_filename}", PORT)
        if returncode != 0:
            sys.exit(1)

        # we pushed the ipa file as root, so we have to fix the permission
        # so that TrollStore can install the ipa properly
        returncode, _, _ = run_usb(f"chmod 644 {IPA_DIR}/{ipa_filename}", PORT)
        if returncode != 0:
            sys.exit(1)

        # use trollstorehelper binary to install the binary
        log("info", "finding 'trollstorehelper'")
        returncode, trollstorehelper, err = run_usb(
            "ls -d /var/containers/Bundle/Application/*/TrollStore.app/trollstorehelper 2>/dev/null", 
            PORT
            )
        if returncode != 0:
            log("error", f"error while finding 'trollstorehelper' ({returncode}): {err.strip()}")
            sys.exit(1)

        # the output looks like this:
        # /var/containers/Bundle/Application/A64E2DCD-4CC8-4B6E-8549-8187722A5957/TrollStore.app/trollstorehelper*
        # there's a '*', we can not execute that command because "trollstorehelper*" doesn't exist
        # so, we need to strip the '*'
        trollstorehelper = trollstorehelper.strip().rstrip('*')

        if not trollstorehelper:
            log("error", "'trollstorehelper' could not be found")
            sys.exit(1)

        log("success", f"found 'trollstorehelper' at '{trollstorehelper}'")

        log("info", f"using 'trollstorehelper' to install {ipa_filename}")

        returncode, _, _ = run_usb(f"{trollstorehelper} install /private/var/mobile/{ipa_filename}", PORT)
        if returncode != 0:
            sys.exit(1)
        
        log("success", f"installed {ipa_filename} successfully")

    finally:
        try:
            # remove the ipa after done installing
            log("info", f"removing '{ipa_filename}' at {IPA_DIR}/{ipa_filename}")

            returncode, _, _ = run_usb(f"rm -f {IPA_DIR}/{ipa_filename}", PORT)
            if returncode != 0:
                sys.exit(1)
        finally:
            stop_iproxy(iproxy)

if __name__ == "__main__":
    main()
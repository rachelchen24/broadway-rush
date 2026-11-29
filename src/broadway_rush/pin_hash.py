"""Make the Refresh PIN's hash for Vercel (SPEC 6.3). The PIN itself is never saved anywhere.

    py -m broadway_rush.pin_hash     # asks for the PIN twice (hidden), prints REFRESH_PIN_HASH's value

Paste the printed line into Vercel > Project > Settings > Environment Variables as REFRESH_PIN_HASH, then redeploy.
To change the PIN, run this again and replace the value. Matches web/api/refresh.js (scrypt, N=16384, r=8, p=1).
"""

import base64
import getpass
import hashlib
import os
import sys


def main():
    pin = getpass.getpass("New Refresh PIN (hidden): ").strip()
    if len(pin) < 6:
        sys.exit("Use at least 6 characters; a short PIN is easy to guess from a leaked hash.")
    if getpass.getpass("Same PIN again: ").strip() != pin:
        sys.exit("The two didn't match; nothing printed.")
    salt = os.urandom(16)
    digest = hashlib.scrypt(pin.encode(), salt=salt, n=16384, r=8, p=1, dklen=32)
    b64 = lambda b: base64.b64encode(b).decode()
    print(f"\nREFRESH_PIN_HASH value (paste into Vercel):\nscrypt${b64(salt)}${b64(digest)}")


if __name__ == "__main__":
    main()

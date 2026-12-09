"""Sign in to the shop as one of its test users, and save the token for curl.

    python tools/sign-in.py alice

It asks Keycloak for a token (with the user's password), shows what's inside
the token, and saves an "Authorization: Bearer ..." header in token-alice.txt.
Then any curl command can send it with:  -H @token-alice.txt

Test users (see keycloak/shop-realm.json), both customers:
    alice    password: alice-password
    bob    password: bob-password

Real apps sign people in through the browser (like the web shop on port 3000).
This "password" shortcut is only for testing from the terminal.
"""
import base64
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

KEYCLOAK = "http://localhost:8080/realms/shop"

if len(sys.argv) != 2:
    sys.exit("Usage: python tools/sign-in.py USERNAME   (alice or bob)")
username = sys.argv[1]

form = urllib.parse.urlencode({
    "grant_type": "password", "client_id": "shop-app",
    "username": username, "password": f"{username}-password",
}).encode()
try:
    with urllib.request.urlopen(KEYCLOAK + "/protocol/openid-connect/token", form) as r:
        token = json.load(r)["access_token"]
except urllib.error.HTTPError as e:
    sys.exit(f"Keycloak said {e.code}: {e.read().decode()}")
except urllib.error.URLError as e:
    sys.exit(f"Couldn't reach Keycloak at {KEYCLOAK}: is it running? ({e.reason})")

# A JWT is three parts, separated by dots: header.payload.signature.
# The payload is base64-encoded JSON: anyone can read it. Only the signature
# proves Keycloak wrote it, and the orders service checks that.
payload = token.split(".")[1]
claims = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))

print(f"Signed in as {claims['preferred_username']}. Inside the token:")
print(f"  iss (who issued it):     {claims['iss']}")
print(f"  preferred_username:      {claims['preferred_username']}")
print(f"  roles:                   {', '.join(claims.get('realm_access', {}).get('roles', []))}")
print(f"  exp (expires):           {time.strftime('%H:%M:%S', time.localtime(claims['exp']))}"
      f"  (in {claims['exp'] - int(time.time())} seconds)")

filename = f"token-{username}.txt"
with open(filename, "w") as f:
    f.write(f"Authorization: Bearer {token}\n")
print(f"Saved in {filename}. Use it with:  curl -H @{filename} ...")

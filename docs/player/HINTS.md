# Hints

Three hints per stage. Level 1 is a nudge and gives nothing away; level 2 names
the technique; level 3 is close to the step. Open only what you need — each hint
is hidden until you expand it, so you stay in control of how much you see. The
local dashboard serves the same hints one level at a time.

---

## Stage 1 — Into the portal

<details><summary>Hint 1</summary>

The portal is the only way in. What might the site prefer that visitors and
crawlers not look at?
</details>

<details><summary>Hint 2</summary>

A leftover backup under `/static/legacy/` shows how the agent login query is
built — the username field is pasted straight into the query, and a test account
is named.
</details>

<details><summary>Hint 3</summary>

Sign in as the test agent with an injection that comments out the rest of the
query, e.g. a username of `agent01' --`.
</details>

## Stage 2 — A note someone else reads  (web flag)

<details><summary>Hint 1</summary>

Your notes do not stay with you — someone else reviews them. Where does your
input get shown, and whose session shows it?
</details>

<details><summary>Hint 2</summary>

A supervisor opens new notes shortly after they are filed, and their session can
reach an area yours cannot. Their session is not protected from script.
</details>

<details><summary>Hint 3</summary>

File a note that runs in the supervisor's browser and sends the operations
dashboard (or their session) back to a listener you control; the web flag is on
that dashboard.
</details>

## Stage 3 — An image that runs

<details><summary>Hint 1</summary>

The operations dashboard accepts an uploaded image. What happens to the file
after it is uploaded?
</details>

<details><summary>Hint 2</summary>

The upload only checks the first bytes of the file, and a preview renders the
file as a template.
</details>

<details><summary>Hint 3</summary>

Upload a file that is a valid image at the front and carries a template
expression in its body, then trigger the preview to run code on the host.
</details>

## Stage 4 — What the host remembers

<details><summary>Hint 1</summary>

You have a foothold now. Operations tasks leave artifacts behind — where do
backups usually end up?
</details>

<details><summary>Hint 2</summary>

A packet capture under `/var/backups/ops` recorded an internal sync that
authenticated in the clear.
</details>

<details><summary>Hint 3</summary>

Follow the recorded session to read the `svc-sync` account name and password.
</details>

## Stage 5 — Inward  (user flag)

<details><summary>Hint 1</summary>

The credentials you just recovered are not for this host. Where else might the
same account work?
</details>

<details><summary>Hint 2</summary>

The internal host reuses that account for remote access and accepts connections
only from the perimeter.
</details>

<details><summary>Hint 3</summary>

Pivot through your foothold and open a session on the internal host as
`svc-sync`; the user flag is in the home directory.
</details>

## Stage 6 — History that was never really deleted

<details><summary>Hint 1</summary>

The team keeps its work somewhere with a history. Which internal service would
that be?
</details>

<details><summary>Hint 2</summary>

A deploy credential was committed to the infrastructure repository and later
removed — but removal does not erase history.
</details>

<details><summary>Hint 3</summary>

Read the history of the deploy script to recover the `ops-deploy` password (or
decrypt the short-code file that replaced it), then switch to that account.
</details>

## Stage 7 — The store the last account could not open

<details><summary>Hint 1</summary>

This account can reach something the previous one could not. What is restricted
to `ops-deploy`?
</details>

<details><summary>Hint 2</summary>

An encrypted store under `/opt/vault` ships with the small program that unlocks
it, and the key comes from a fixed value plus a short numeric code.
</details>

<details><summary>Hint 3</summary>

Try every value of the short code to decrypt the store, recover `svc-admin`, and
switch to that account.
</details>

## Stage 8 — To root  (root flag)

<details><summary>Hint 1</summary>

This account was trusted with a single task as root. What exactly is it allowed
to run?
</details>

<details><summary>Hint 2</summary>

The permitted helper calls a common command by name instead of by full path, and
the elevated environment is not reset.
</details>

<details><summary>Hint 3</summary>

Place your own program with that command's name ahead of the real one in your
search path, run the helper, and read `/root/root.txt` as root.
</details>

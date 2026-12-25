# HQ Calling: voice helper

Helper program for the Arma Reforger mod **HQ Calling**. A Game Master or admin writes an order, and everyone on that side with a radio on the main frequency hears it spoken over the radio.

The mod cannot create a voice by itself. This program does it, on the same machine as your game server, using [Piper](https://github.com/OHF-Voice/piper1-gpl). Players only need the mod.

## Quick install (Linux)

1. Download this repository (**Code > Download ZIP**), unpack it on the server and run in its folder:

   ```
   sudo bash install.sh
   ```

   It should finish with `helper answers: ok`.
2. Open TCP port **18765**.
3. Add the mod to the server, log in as admin and type `#hq US test` in chat.
4. Set `playerUrl` in `HQCalling.json`, in the server's profile folder, to `http://YOUR_SERVER_IP:18765/`.
5. Type `#hq US All units, move to the northern bridge`, or place an **HQ order (voice)** task as Game Master.

Windows, troubleshooting and removal: see [INSTALL.txt](INSTALL.txt).

## Files

| File | What it is |
|---|---|
| `hq_calling.py` | The helper program |
| `install.sh` | Installs it as a service on Linux |
| `INSTALL.txt` | The full guide |
| `sample.wav` | What it sounds like |

## Good to know

- Early version, English only.
- Only the server machine itself can ask for new messages. Anyone with a message's random address can download it, over a connection that is not encrypted.
- Piper (GPL-3.0-or-later) and the "Joe" voice (CC0) are downloaded during installation and are not part of this repository.
- Made with AI assistance. Unofficial fan project, not affiliated with Bohemia Interactive.

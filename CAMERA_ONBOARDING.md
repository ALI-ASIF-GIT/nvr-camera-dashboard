# Adding cameras: NVR method and single-camera method

Admin > Manage > NVRs > **Add cameras**. Nothing existing is removed: the old way (type the number of cameras) is the **Add without searching** button.

| Method | Enter | Result |
|---|---|---|
| **Recorder (NVR)** | NVR IP, web page port (usually 80), video port (554), brand, login | **Find cameras** lists channel, name, camera IP:port and online/offline. Tick, rename, save. |
| **Single camera** | Camera IP, video port, brand, login | **Test connection**, then **Add camera**. |

## How Find cameras works (`discover.py`, nothing is saved until Add)
1. Hikvision: ISAPI. Dahua / CP Plus: CGI (`ChannelTitle`, `RemoteDevice`).
2. If that fails or lists nothing: each channel's RTSP stream is tried (brand "Other" always does this).
3. Optional "different login for finding cameras" is used once, never saved.
4. **Refresh cameras** (per NVR) adds new channels and updates addresses, using the saved login.

## Safety for real NVRs
- A wrong password is tried once (not once per camera) so the NVR account does not lock.
- Per-camera live status from the NVR is **off by default** (Hikvision only). Turn on with environment variable `PER_CAMERA_STATUS=1`. It checks once a minute and stops for an hour after a rejected login.
- Viewers never receive camera IPs, ports or logins.
- Database upgrade only adds columns (`nvrs.kind`, `nvrs.web_port`, `cameras.src_ip`, `cameras.src_port`, `cameras.src_online`). Old versions of the app ignore them, so rollback is safe.

## Check an NVR from the PC (read-only, about 5 requests)
```
python probe_nvr.py [NVR_IP] --user viewer --vendor cpplus --raw
```
Asks for the password at the prompt (not stored). `--raw` also prints the NVR replies with logins hidden.

## Tests
`python tests/test_discovery.py` runs against mock Hikvision / Dahua / RTSP servers. Not yet tried on a real NVR.

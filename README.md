# NVR Camera Dashboard

<p align="center">
  <img src="assets/nvr-dashboard-banner.svg" alt="Animated illustration of a secure camera dashboard and connected camera network" width="100%">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/FastAPI-Python-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI and Python">
  <img src="https://img.shields.io/badge/Access-Role%20%26%20Area%20Scoped-6A5ACD?style=for-the-badge" alt="Role and area scoped access">
  <img src="https://img.shields.io/badge/Streams-go2rtc-F4A62A?style=for-the-badge" alt="go2rtc camera streams">
</p>

<p align="center">
  <b>One dashboard for authorized camera access.</b><br>
  Built by <b>Asif Ali</b> · Public source snapshot with organization-specific branding and deployment data removed.
</p>

<p align="center"><a href="#dashboard-capabilities">Capabilities</a> · <a href="#how-a-camera-view-works">Architecture</a> · <a href="#run-the-real-local-app-windows-powershell">Run locally</a></p>

A dashboard for managing authorized access to cameras connected to network video recorders (NVRs). Local deployment configuration and runtime data are excluded.

## The problem

When cameras are spread across several buildings or wards, people need a clear way to find the right location and view its cameras. Sharing recorder addresses or credentials with every viewer is also difficult to manage and exposes infrastructure details.

## The proposed solution

Users sign in to one dashboard, choose a location, and view the cameras available there. Administrators manage locations, NVRs, cameras, and user access from the same interface. Recorder connection details stay on the server; browser users do not receive NVR credentials or connect directly to an NVR.

## Dashboard capabilities

- Location-based camera dashboard with camera and connection status, plus searchable location and area lists.
- Location pages show access-controlled live camera tiles. Streams start when tiles approach the viewport and are capped at six concurrent previews to limit load.
- Five role levels: Admin (full system control), Manager (user-access management, Logs and recording approvals), IT Support (camera access and recording approvals), User (camera access scoped by location/area), and Office/TV (a fixed camera set). Admin assigns roles separately from each person's name/username. Existing Viewer accounts migrate to User on startup.
- Admin tools for locations, areas within locations, NVRs, cameras, and users, including edits and access controls. Cameras stay connected to their NVR and can also be assigned to a named area such as Main Gate or Basement. New NVRs can set an optional default area for generated cameras; each camera's area can be changed later. User and IT Support accounts can be limited to selected areas within their allowed locations; camera lists, counts, area lists, snapshots, and live streams all enforce that restriction on the server. Cameras without an area assignment are hidden from area-restricted accounts.
- Users can request approval for a precise camera/time window, separately for playback or download. Admins, managers and IT Support review requests in the Requests page; self-approval is blocked and camera/area access is checked again before any approved action. This prototype stores requests and assigns an export ID, but does not serve archived footage yet: playback/export needs the exact recorder model and firmware and its supported archive interface.
- Audit logs for sign-ins, camera views, and management changes. Admins and managers can delete individually selected entries or clear a chosen duration (days, hours, minutes), a custom date/time range, or all time after confirming their current password. Users and IT Support do not see Logs or its clear control; the API enforces the same role check. A retained audit entry records who cleared the logs and how many entries were removed.
- Local SQLite storage, with NVR credentials encrypted at rest.

## How a camera view works

```mermaid
flowchart LR
    U[User browser] -->|Sign in and choose a location| D[Dashboard API]
    D -->|Check role and location access| DB[(SQLite database)]
    D -->|Register and request stream| G[go2rtc on the local server]
    G -->|RTSP sub-stream| N[NVR on the internal network]
    G -->|Camera stream| D
    D -->|Authenticated snapshot or MJPEG| U
```

1. An administrator creates a location, adds named areas within it (for example, Main Gate and Basement), then adds its NVR and registers camera channels.
2. When adding an NVR, the administrator can choose a default area for its generated cameras. Individual cameras can be assigned or moved from Manage > Cameras. Areas are location-specific and can contain cameras from multiple NVRs at that location.
3. When creating or editing a User or IT Support account, an administrator can allow all areas in the granted locations or select specific areas. The edit dialog uses click-to-select checkbox lists for locations and areas; area choices are filtered to the selected locations. Restricted accounts only see the areas and cameras selected for them. Unassigned cameras are hidden from area-restricted accounts.
4. A user signs in. The API checks the user's role, permitted locations, and (for restricted User or IT Support accounts) permitted areas before returning camera data or a stream.
5. The location page lists every area the user is allowed to see, including allowed areas with no cameras yet, as full-width sections with clear camera and online counts. Areas without cameras stay compact and give administrators a direct link to Manage > Cameras.
6. The dashboard requests snapshots or a live view through the backend.
7. The backend retrieves the stream through go2rtc. The browser never receives the NVR username or password.
8. Actions such as sign-ins, camera views, and configuration changes are recorded in the audit log.

## Technology

- **Backend:** Python, FastAPI, Uvicorn, Pydantic, HTTPX
- **Frontend:** HTML, CSS, and vanilla JavaScript, with a locally bundled Space Grotesk variable typeface
- **Data:** SQLite
- **Camera streaming:** go2rtc, using RTSP sub-streams and a backend MJPEG/snapshot proxy
- **Security building blocks:** salted scrypt password hashes, signed HttpOnly session cookies, encrypted NVR credentials, role/location checks, and login lockout

Deployment is environment-specific and is not configured by this repository. Production use requires an approved network setup, HTTPS, account policy, protected storage, and operational procedures.

### Theme palettes

Dark mode uses the supplied violet amber palette: Obsidian `#1A1A1F`, Indigo `#2D2B55`, Violet `#6A5ACD`, Mauve `#A678B9`, Cream `#F0D9B5`, and Amber `#F4A62A`. Cream and amber bring warmth to the dark surfaces, while layered indigo and violet frame panels and active states. Light mode reverses the same palette with warm cream surfaces, deep indigo text, and violet/amber accents. Theme changes cross-fade and respect reduced-motion preferences. The theme follows the browser preference on first visit and can be changed with the theme control.

## Run the real local app (Windows PowerShell)

From the repository folder:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Start the dashboard API:

```powershell
python -m uvicorn app:app --host 127.0.0.1 --port 8000
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). On a fresh database there is no default admin password: set a unique `ADMIN_PASSWORD` of at least 12 characters before the first startup. The app refuses to create the initial admin account without it and never prints it to the console. In PowerShell, set it in the same window before starting Uvicorn:

```powershell
$env:ADMIN_PASSWORD = "replace-with-a-unique-12+-character-password"
```

The password is only used to create the first admin account; changing it later requires changing it in the dashboard. Existing local database and encryption-key files are not included in this repository.

`start.ps1` binds Uvicorn to `0.0.0.0:8000` and does not provide TLS. Do not expose that port directly to the internet or an untrusted network. For network use, place the app behind the organization's HTTPS reverse proxy, restrict the backend port to that proxy, and set `SECURE_COOKIE=1` for the app process. The secure-cookie flag does not encrypt HTTP traffic by itself.

### Camera streaming setup

The dashboard API can run without go2rtc, but snapshots and live camera feeds require a separately installed go2rtc process using a local `go2rtc.yaml` configuration. By default, the API expects its local API at `http://127.0.0.1:1984`; override this with `GO2RTC_URL` if needed. Add NVRs and cameras in Manage after the stream gateway is running. Confirm the RTSP paths for your recorder model before testing a real feed. Archived playback/export is not implemented; it requires validating the recorder model, firmware, and supported archive interface.

The interface uses Space Grotesk throughout: its distinctive geometric forms give the dashboard a technical voice while remaining legible in dense tables and controls. The variable font is bundled locally under the SIL Open Font License, so no external font request is needed. Technical values retain a monospaced fallback.

## Testing status and next steps

- **Deployment:** network, HTTPS, and data-protection settings must be configured for the target environment; no production deployment configuration is included here.
- **Recorder integration:** live camera feeds depend on the deployed go2rtc/network setup and model-specific RTSP support. Archived playback/export remains unimplemented in this codebase until the recorder model, firmware, and supported archive interface are integrated.
- **Operations:** maintain an approved access policy, secure transport, protected storage, backups, and support process. Do not expose the local development server directly to the public internet.

## Repository hygiene

The local `data/` directory contains the SQLite database and encryption/signing keys, so it is ignored by Git. NVR connection files, generated previews, virtual environments, local backups, and `.env` files are ignored as well. Never commit real NVR addresses, credentials, keys, footage, or other private operational data. No open-source license is included; this public copy is provided for source inspection, and all rights remain with the applicable rights holders.

## Camera detail view

Camera pages keep recording requests, approval status, and request history in the main column, with a compact live preview beside them on desktop. The preview can still be opened full screen when needed. On smaller screens the preview moves above the recording controls to keep the page readable.

Recording requests use separate themed date and time fields. The custom calendar has Clear, Select, and Today actions. Choose start/end dates, then start/end hours and minutes, and select **Set time range** to confirm before requesting playback or a download.

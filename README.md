# Practical 3: Streamlit + FastAPI on Ubuntu Server

A beginner-friendly two-service project:
- Streamlit frontend: `http://UBUNTU_IP:8501`
- FastAPI backend: `http://UBUNTU_IP:8000`
- FastAPI Swagger docs: `http://UBUNTU_IP:8000/docs`
- SQLite database: `backend/tasks.db` (created automatically)

The project is a simple Task Manager with Create, Read, Update, and Delete operations.

## 1. Requirements

- Ubuntu Server VM in VirtualBox
- VirtualBox network adapter set to **Bridged Adapter** for easiest LAN access
- Python 3 and `venv`
- Windows browser on the same local network

## 2. Copy/extract the ZIP into Ubuntu

Copy this ZIP into Ubuntu using your VirtualBox shared folder, USB, or another transfer method.

Example if your shared folder is named `myproject`:
```bash
sudo mkdir -p /media/shared
sudo mount -t vboxsf myproject /media/shared
mkdir -p ~/projects
unzip /media/shared/ubuntu-streamlit-fastapi.zip -d ~/projects
cd ~/projects/ubuntu-streamlit-fastapi
```

If `unzip` is missing:
```bash
sudo apt update
sudo apt install unzip -y
```

If the shared folder mount fails, use VirtualBox Guest Additions and make sure the folder name matches the name configured in VirtualBox.

## 3. Install Python tools

```bash
sudo apt update
sudo apt install python3 python3-pip python3-venv -y
python3 --version
```

Python 3.10 or newer is recommended.

## 4. Create and activate a virtual environment

Run from the project root:
```bash
python3 -m venv venv
source venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

You should see `(venv)` at the start of your terminal prompt.

## 5. Start the FastAPI backend

Open Terminal 1:
```bash
cd ~/projects/ubuntu-streamlit-fastapi
source venv/bin/activate
uvicorn backend.app.main:app --host 0.0.0.0 --port 8000
```

Expected log includes a line similar to:
`Uvicorn running on http://0.0.0.0:8000`

Test inside Ubuntu:
```bash
curl http://127.0.0.1:8000/health
```
Expected:
```json
{"status":"ok","service":"fastapi"}
```

Open the API documentation in a browser:
`http://UBUNTU_IP:8000/docs`

Keep Terminal 1 running.

## 6. Start the Streamlit frontend

Open Terminal 2 (do not stop Terminal 1):
```bash
cd ~/projects/ubuntu-streamlit-fastapi
source venv/bin/activate
streamlit run frontend/app.py --server.address 0.0.0.0 --server.port 8501
```

Streamlit calls the backend at `http://127.0.0.1:8000` from the Ubuntu machine itself. This is correct even when the browser is on Windows.

## 7. Find the Ubuntu IP address

In another Ubuntu terminal:
```bash
hostname -I
```

Example output: `192.168.1.25`

Use your actual address, not the example.

## 8. Open from Windows

Make sure Windows and Ubuntu are on the same local network. In Windows Chrome, open:
- Streamlit app: `http://192.168.1.25:8501`
- FastAPI docs: `http://192.168.1.25:8000/docs`

Replace `192.168.1.25` with your Ubuntu IP.

## 9. Firewall

Check UFW:
```bash
sudo ufw status
```

If UFW is active, allow access from your trusted local network only. For a simple home/classroom LAN, you can allow the two ports:
```bash
sudo ufw allow 8501/tcp
sudo ufw allow 8000/tcp
```

For a more restrictive setup, allow only your LAN subnet. Example for `192.168.1.x`:
```bash
sudo ufw allow from 192.168.1.0/24 to any port 8501 proto tcp
sudo ufw allow from 192.168.1.0/24 to any port 8000 proto tcp
```
Do not expose these development ports directly to the public internet.

## 10. Test CRUD operations

In the Streamlit page:
1. Enter a task title and optional description, then click **Add task**.
2. Confirm the task appears in the task list.
3. Edit its title/description and click **Save changes**.
4. Mark it complete/incomplete.
5. Delete a task.

You can also test the backend independently at `/docs`.

## 11. Stop the applications

In each running terminal press:
```text
Ctrl + C
```

## 12. Run in background (quick classroom method)

From the project root, with the virtual environment installed:
```bash
nohup ./venv/bin/uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 > backend.log 2>&1 &
nohup ./venv/bin/streamlit run frontend/app.py --server.address 0.0.0.0 --server.port 8501 > frontend.log 2>&1 &
```

Check:
```bash
ps aux | grep -E 'uvicorn|streamlit'
```

Stop them:
```bash
pkill -f 'uvicorn backend.app.main:app'
pkill -f 'streamlit run frontend/app.py'
```

For reliable automatic startup after reboot, use systemd services (next section).

## 13. Optional: Start automatically with systemd

First find your Linux username:
```bash
whoami
```
Find the absolute project path:
```bash
pwd
```
Assume:
- project path: `/home/ubuntu/projects/ubuntu-streamlit-fastapi`
- username: `ubuntu`

Edit the backend service:
```bash
sudo nano /etc/systemd/system/task-api.service
```
Paste this, replacing paths/user if yours differ:
```ini
[Unit]
Description=Task Manager FastAPI Backend
After=network.target

[Service]
User=ubuntu
WorkingDirectory=/home/ubuntu/projects/ubuntu-streamlit-fastapi
ExecStart=/home/ubuntu/projects/ubuntu-streamlit-fastapi/venv/bin/uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

Edit the frontend service:
```bash
sudo nano /etc/systemd/system/task-frontend.service
```
Paste this, replacing paths/user if yours differ:
```ini
[Unit]
Description=Task Manager Streamlit Frontend
After=network.target task-api.service
Requires=task-api.service

[Service]
User=ubuntu
WorkingDirectory=/home/ubuntu/projects/ubuntu-streamlit-fastapi
Environment=API_BASE_URL=http://127.0.0.1:8000
ExecStart=/home/ubuntu/projects/ubuntu-streamlit-fastapi/venv/bin/streamlit run frontend/app.py --server.address 0.0.0.0 --server.port 8501
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

Reload and enable:
```bash
sudo systemctl daemon-reload
sudo systemctl enable --now task-api
sudo systemctl enable --now task-frontend
```

Check:
```bash
sudo systemctl status task-api
sudo systemctl status task-frontend
```

View logs:
```bash
sudo journalctl -u task-api -f
sudo journalctl -u task-frontend -f
```

Stop/disable:
```bash
sudo systemctl disable --now task-frontend task-api
```

## 14. Troubleshooting

### Streamlit says it cannot connect to the API
- Confirm backend terminal/service is running.
- Run `curl http://127.0.0.1:8000/health` on Ubuntu.
- Check that `API_BASE_URL` is not set to your Windows IP. Streamlit Python code executes on Ubuntu, so `127.0.0.1` means the Ubuntu VM.

### Windows browser cannot open either service
- Confirm VirtualBox is using Bridged Adapter.
- Run `hostname -I` and use the current Ubuntu LAN IP.
- Confirm Windows and Ubuntu are on the same network.
- Check `sudo ufw status`.
- Check services are listening: `sudo ss -ltnp | grep -E ':8000|:8501'`.

### Port already in use
Use another port, or identify the process:
```bash
sudo ss -ltnp | grep ':8000'
sudo ss -ltnp | grep ':8501'
```

### Changes to Python files
Restart the relevant service/command after editing. Streamlit may automatically rerun frontend changes, but restart Uvicorn after backend code changes.

## 15. Important security notes

This is a learning project for a trusted local network. It has no login/authentication and should not be exposed to the public internet as-is. For production, add authentication, HTTPS, input validation, backups, secrets management, and a reverse proxy/firewall policy.

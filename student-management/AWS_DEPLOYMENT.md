# 🚀 AWS Deployment Guide — Student Management System

## Architecture Overview
```
Internet → EC2 (Flask + Gunicorn) → RDS PostgreSQL
              ↓
         Security Groups
```

---

## Option 1: EC2 + RDS (Recommended for Beginners)

### Step 1 — AWS Account Setup
1. AWS Console pe login karein: https://console.aws.amazon.com
2. Region select karein (e.g., ap-south-1 = Mumbai)

---

### Step 2 — RDS Database Create Karein

1. AWS Console → RDS → "Create database"
2. Settings:
   - Engine: **PostgreSQL**
   - Template: **Free tier**
   - DB Instance: `studentsdb`
   - Master username: `admin`
   - Password: `YourStrongPassword123!`
   - Instance: `db.t3.micro`
   - Public access: **No** (EC2 se private access)
3. VPC Security Group: Note karo **RDS endpoint URL**

---

### Step 3 — EC2 Instance Launch Karein

1. AWS Console → EC2 → "Launch Instance"
2. Settings:
   - Name: `student-app-server`
   - AMI: **Ubuntu 22.04 LTS**
   - Instance type: `t2.micro` (free tier)
   - Key pair: Naya banao, `.pem` file download karo
   - Security Group rules:
     - SSH: Port 22 (sirf aapki IP)
     - HTTP: Port 80 (0.0.0.0/0)
     - Custom TCP: Port 5000 (0.0.0.0/0)

3. Launch karo

---

### Step 4 — EC2 pe Connect aur App Deploy

```bash
# Terminal mein EC2 se connect karo
chmod 400 your-key.pem
ssh -i your-key.pem ubuntu@YOUR_EC2_PUBLIC_IP

# System update
sudo apt update && sudo apt upgrade -y

# Python aur dependencies install
sudo apt install python3-pip python3-venv git nginx -y

# App upload karo (local machine se)
# Alag terminal mein:
scp -i your-key.pem -r ./student-management ubuntu@YOUR_EC2_IP:/home/ubuntu/

# EC2 terminal mein wapas:
cd /home/ubuntu/student-management

# Virtual environment
python3 -m venv venv
source venv/bin/activate

# Dependencies install
pip install -r requirements.txt
pip install psycopg2-binary

# .env file banao
cp .env.example .env
nano .env
# DATABASE_URL ko RDS endpoint se update karo:
# DATABASE_URL=postgresql://admin:YourPassword@your-rds-endpoint.rds.amazonaws.com:5432/studentsdb
```

---

### Step 5 — Gunicorn Service Setup (Auto-restart)

```bash
# Systemd service file banao
sudo nano /etc/systemd/system/student-app.service
```

Paste karo:
```ini
[Unit]
Description=Student Management Flask App
After=network.target

[Service]
User=ubuntu
WorkingDirectory=/home/ubuntu/student-management
Environment="PATH=/home/ubuntu/student-management/venv/bin"
EnvironmentFile=/home/ubuntu/student-management/.env
ExecStart=/home/ubuntu/student-management/venv/bin/gunicorn \
    --workers 2 \
    --bind 0.0.0.0:5000 \
    app:app
Restart=always

[Install]
WantedBy=multi-user.target
```

```bash
# Service enable aur start karo
sudo systemctl daemon-reload
sudo systemctl enable student-app
sudo systemctl start student-app
sudo systemctl status student-app
```

---

### Step 6 — Nginx Reverse Proxy (Port 80)

```bash
sudo nano /etc/nginx/sites-available/student-app
```

Paste karo:
```nginx
server {
    listen 80;
    server_name YOUR_EC2_PUBLIC_IP;

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }
}
```

```bash
sudo ln -s /etc/nginx/sites-available/student-app /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

✅ **App ab http://YOUR_EC2_PUBLIC_IP pe accessible hai!**

---

## Option 2: Docker + AWS ECS (Advanced)

```bash
# Docker image build karo
docker build -t student-app .

# AWS ECR mein push karo
aws ecr create-repository --repository-name student-app --region ap-south-1
aws ecr get-login-password | docker login --username AWS --password-stdin YOUR_ACCOUNT_ID.dkr.ecr.ap-south-1.amazonaws.com
docker tag student-app:latest YOUR_ACCOUNT_ID.dkr.ecr.ap-south-1.amazonaws.com/student-app:latest
docker push YOUR_ACCOUNT_ID.dkr.ecr.ap-south-1.amazonaws.com/student-app:latest

# Phir ECS Console mein:
# 1. Cluster banao
# 2. Task Definition mein ECR image use karo
# 3. Service create karo with Load Balancer
```

---

## Option 3: AWS Elastic Beanstalk (Easiest!)

```bash
# Install EB CLI
pip install awsebcli

# Procfile banao (root folder mein)
echo "web: gunicorn app:app" > Procfile

# Initialize
eb init student-app --platform python-3.11 --region ap-south-1

# Environment create aur deploy
eb create student-app-env

# Environment variables set karo
eb setenv DATABASE_URL=postgresql://... SECRET_KEY=...

# Deploy update
eb deploy

# URL dekho
eb open
```

---

## Security Checklist ✅

- [ ] `.env` file ko `.gitignore` mein daalo
- [ ] RDS public access band karo
- [ ] EC2 Security Group mein sirf zaroori ports kholo
- [ ] Strong passwords use karo
- [ ] SSL certificate lagao (AWS Certificate Manager - free!)
- [ ] Regular backups enable karo (RDS automated backups)

---

## Estimated AWS Cost (Free Tier)

| Service | Free Tier | Cost after |
|---------|-----------|------------|
| EC2 t2.micro | 750 hrs/month | ~$8/month |
| RDS t3.micro | 750 hrs/month | ~$15/month |
| Data Transfer | 1 GB/month | Minimal |

**Total: FREE for 12 months with AWS Free Tier!**

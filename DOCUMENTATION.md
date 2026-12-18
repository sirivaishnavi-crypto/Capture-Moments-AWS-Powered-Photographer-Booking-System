# Capture Moments – AWS-Powered Photographer Booking System

## 1. Project Overview
**Capture Moments** is a full-stack, beginner-friendly photographer booking web application built with **Python Flask** and **AWS Boto3**. Users can browse photographers by specialty, calculate session pricing in real time, submit bookings, and manage or cancel reservations.

When deployed on AWS, bookings are persisted in **Amazon DynamoDB**, instant notifications are sent via **Amazon SNS**, permissions are governed by **AWS IAM**, and the application runs on **Amazon EC2**. When run locally without AWS credentials, it gracefully falls back to an in-memory demo mode so you can test the entire app immediately.

---

## 2. Folder Structure
```text
Infinite Frames/
├── app.py                  # Python Flask backend + Boto3 AWS integration
├── requirements.txt        # Python dependencies (Flask, Boto3)
├── DOCUMENTATION.md        # Complete project & AWS setup documentation
└── templates/              # All HTML, CSS, and JavaScript files
    ├── index.html          # Home page & photographer directory
    ├── book.html           # Interactive booking form & price calculator
    └── bookings.html       # Bookings dashboard & status management
```
*(Note: No separate `static/` folder is used; CSS and JavaScript are embedded directly inside each HTML template.)*

---

## 3. DynamoDB Database Design

| Table Name | Partition Key | Type | Purpose |
| :--- | :--- | :--- | :--- |
| `CaptureMoments_Photographers` | `photographer_id` | String (`S`) | Stores photographer profiles, specialties, hourly rates, and availability. |
| `CaptureMoments_Bookings` | `booking_id` | String (`S`) | Stores client bookings, event dates, hours, total price, and status. |
| `CaptureMoments_Reviews` | `review_id` | String (`S`) | Stores client ratings and reviews for photographers. |
| `CaptureMoments_Schedules` | `schedule_id` | String (`S`) | Stores photographer availability, booked slots, and blocked dates. |

### How to Create the Tables Manually in AWS Console
1. Sign in to the **AWS Management Console** and open **DynamoDB**.
2. Select your target region (e.g., `us-east-1`).
3. Click **Create table** and repeat for each table below:
   - **Table 1:**
     - Table name: `CaptureMoments_Photographers`
     - Partition key: `photographer_id` (String)
     - Table settings: Default settings (On-demand or Provisioned) → Click **Create table**.
   - **Table 2:**
     - Table name: `CaptureMoments_Bookings`
     - Partition key: `booking_id` (String)
     - Click **Create table**.
   - **Table 3:**
     - Table name: `CaptureMoments_Reviews`
     - Partition key: `review_id` (String)
     - Click **Create table**.

---

## 4. AWS Service Integration

### A. Amazon SNS (Simple Notification Service)
1. Open **Amazon SNS** in the AWS Console → **Topics** → **Create topic**.
2. Choose **Standard**, name it `CaptureMomentsBookings`, and click **Create topic**.
3. Copy the **Topic ARN** (e.g., `arn:aws:sns:us-east-1:123456789012:CaptureMomentsBookings`).
4. Create a **Subscription** (Protocol: `Email`, Endpoint: your email address) and confirm the subscription email.
5. Set the environment variable `SNS_TOPIC_ARN` before running `app.py`.

### B. AWS IAM (Identity and Access Management)
Create an IAM Role (for EC2) or IAM User (for local testing) with permissions for:
- `dynamodb:PutItem`, `dynamodb:GetItem`, `dynamodb:Scan`, `dynamodb:UpdateItem` on the three `CaptureMoments_*` tables.
- `sns:Publish` on your `CaptureMomentsBookings` SNS topic.

### C. Amazon EC2 Deployment
1. Launch an **Amazon Linux 2023** or **Ubuntu** EC2 instance (`t2.micro` / `t3.micro`).
2. In **Security Group** inbound rules, allow **TCP port 5000** (or 80 if using Nginx) from `0.0.0.0/0`.
3. Attach your **IAM Role** to the EC2 instance (Actions → Security → Modify IAM role).
4. SSH into the instance and run:
   ```bash
   sudo yum update -y && sudo yum install -y python3-pip
   pip3 install -r requirements.txt
   export AWS_REGION=us-east-1
   export SNS_TOPIC_ARN=arn:aws:sns:us-east-1:YOUR_ACCOUNT_ID:CaptureMomentsBookings
   python3 app.py
   ```
5. Open `http://<YOUR_EC2_PUBLIC_IP>:5000` in your browser.

---

## 5. Running Locally
```bash
pip install -r requirements.txt
python app.py
```
Then open `http://127.0.0.1:5000` in your browser.

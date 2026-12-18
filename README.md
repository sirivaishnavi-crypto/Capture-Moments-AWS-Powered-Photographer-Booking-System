# Capture Moments — Luxury Photography Booking Platform

**Capture Moments** is a modern, responsive online photography booking platform built with **HTML, CSS, JavaScript**, **Node.js + Express**, and **AWS Cloud Services** (**Amazon S3, AWS Lambda, Amazon API Gateway, Amazon DynamoDB, and Amazon Cognito**).

When AWS credentials are not configured, Capture Moments runs automatically in **Local Development Mode** using a local JSON datastore (`/data/db.json`), local S3 mock file storage (`/uploads/`), and local JWT + bcryptjs authentication—so every single feature works out of the box.

---

## Color Palette & Design Philosophy

- **Obsidian Black** (`#0b0b0e`) & **Charcoal** (`#141419`)
- **Warm Cream** (`#f8f4ec` / `#efe7d8`)
- **Pure White** (`#ffffff`)
- **Champagne Gold** (`#c9a24d` / `#e4c578`)
- Fully responsive layout across laptops, tablets, and mobile phones with smooth scroll-reveal animations, hover effects, toast notifications, and inline form validation.

---

## Project Folder Structure

```text
Infinite Frames/
├── aws/
│   ├── awsConfig.js          # Central AWS config & automatic Local/Cloud mode detection
│   ├── cognitoService.js     # Amazon Cognito auth + Local JWT/bcryptjs fallback
│   ├── dynamoService.js      # Amazon DynamoDB client + Local /data/db.json seed & CRUD
│   ├── lambdaHandlers.js     # Serverless AWS Lambda + API Gateway proxy handlers
│   └── s3Service.js          # Amazon S3 image upload/delete + Local /uploads fallback
├── middleware/
│   └── authMiddleware.js     # JWT verification & role-based route protection
├── routes/
│   ├── adminRoutes.js        # Admin overview, stats, activity log & cloud status
│   ├── authRoutes.js         # Register, login, forgot/reset password, profile (/me)
│   ├── bookingRoutes.js      # Create, list, accept/reject/cancel/complete bookings
│   ├── categoryRoutes.js     # CRUD for photography categories
│   └── photographerRoutes.js # Discovery, profile editing, photo & portfolio uploads
├── public/
│   ├── css/
│   │   └── styles.css        # Shared responsive luxury stylesheet
│   ├── js/
│   │   ├── api.js            # Shared API client, session state, navbar & UI helpers
│   │   ├── home.js           # Home page categories, photographers, portfolio modal & contact
│   │   ├── auth.js           # Registration, login & forgot-password flows
│   │   ├── booking.js        # Session booking form & live price summary
│   │   ├── customer-dashboard.js
│   │   ├── photographer-dashboard.js
│   │   └── admin-dashboard.js
│   ├── images/               # Curated photography assets
│   ├── index.html            # Home Page ("Every Moment Deserves to Be Captured.")
│   ├── register.html         # User & Photographer Registration Page
│   ├── login.html            # Login & Password Reset Page
│   ├── booking.html          # Photography Booking Page
│   ├── customer-dashboard.html
│   ├── photographer-dashboard.html
│   └── admin-dashboard.html
├── .env.example              # Environment template for Local & AWS configuration
├── package.json
└── server.js                 # Express server & static frontend host
```

---

## Running Locally (Local Development Mode)

1. Install dependencies (already installed if `node_modules/` is present):
   ```bash
   npm install
   ```
2. Verify `.env` has `USE_AWS=false` (default).
3. Start the server:
   ```bash
   npm start
   ```
4. Open [http://localhost:3000](http://localhost:3000) in your browser.

### Demo Accounts (Local Mode)
All seeded accounts share the password `Password123!`:

| Role | Email | Dashboard |
| --- | --- | --- |
| **Customer** | `customer@capturemoments.com` | `/customer-dashboard.html` |
| **Photographer** | `elena@capturemoments.com` | `/photographer-dashboard.html` |
| **Admin** | `admin@capturemoments.com` | `/admin-dashboard.html` |

In Local Mode, Forgot Password generates the demo verification code `CM-2026`.

---

## Step-by-Step AWS Cloud Integration

Once you are ready to connect real AWS resources:

### 1. Amazon S3 (Photography Image Storage)
1. Create an S3 bucket (e.g., `capture-moments-media-bucket`) in your chosen region (`us-east-1`).
2. Configure public read policy (or CloudFront distribution) for `profiles/*` and `portfolio/*` prefixes, plus CORS allowing `GET, PUT, POST, DELETE`.

### 2. Amazon DynamoDB (Database)
Create 5 DynamoDB tables with Partition Key `id` (`String`):
- `CaptureMoments_Users`
- `CaptureMoments_Photographers`
- `CaptureMoments_Categories`
- `CaptureMoments_Bookings`
- `CaptureMoments_Activity`

### 3. Amazon Cognito (Authentication)
1. Create a Cognito User Pool with email sign-in and a custom attribute `custom:role`.
2. Create an App Client with `ALLOW_USER_PASSWORD_AUTH` enabled (no client secret for direct SDK calls).
3. Copy `COGNITO_USER_POOL_ID` and `COGNITO_CLIENT_ID` into `.env`.

### 4. AWS Lambda & Amazon API Gateway (Serverless Backend)
1. Package `aws/` and `node_modules/` and deploy the functions exported in `aws/lambdaHandlers.js`:
   - `healthHandler` → `GET /api/health`
   - `registerHandler` → `POST /api/auth/register`
   - `loginHandler` → `POST /api/auth/login`
   - `getPhotographersHandler` → `GET /api/photographers`
   - `createBookingHandler` → `POST /api/bookings`
   - `uploadMediaHandler` → `POST /api/uploads`
2. Enable CORS in API Gateway and optionally set `window.CAPTURE_MOMENTS_API_BASE` on the frontend if serving static files from S3/CloudFront.

### 5. Activate AWS Mode in `.env`
Update `.env` with your IAM credentials and set:
```env
USE_AWS=true
AWS_REGION=us-east-1
AWS_ACCESS_KEY_ID=your_access_key
AWS_SECRET_ACCESS_KEY=your_secret_key
AWS_S3_BUCKET=capture-moments-media-bucket
COGNITO_USER_POOL_ID=us-east-1_xxxxxxxxx
COGNITO_CLIENT_ID=xxxxxxxxxxxxxxxxxxxxxxxxxx
```
Restart `npm start` — the Admin Dashboard's **AWS Cloud Integration Status** panel will automatically reflect live AWS connections.

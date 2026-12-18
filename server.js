/**
 * server.js
 * Capture Moments — Main Express Server
 * Serves the static HTML/CSS/JS frontend, local S3 mock uploads,
 * and REST API endpoints (mirrored by AWS Lambda handlers for API Gateway).
 */

require('dotenv').config();
const path = require('path');
const express = require('express');
const cors = require('cors');

const { ensureLocalDb, logActivity } = require('./aws/dynamoService');
const { getCloudStatus } = require('./aws/awsConfig');

const authRoutes = require('./routes/authRoutes');
const categoryRoutes = require('./routes/categoryRoutes');
const photographerRoutes = require('./routes/photographerRoutes');
const bookingRoutes = require('./routes/bookingRoutes');
const adminRoutes = require('./routes/adminRoutes');

const app = express();
const PORT = process.env.PORT || 3000;

// Initialize local mock database on startup when running in Local Dev Mode
ensureLocalDb();

// Middleware
app.use(cors());
app.use(express.json({ limit: '10mb' }));
app.use(express.urlencoded({ extended: true }));

// Static assets & uploaded photography media (S3 mock directory)
app.use(express.static(path.join(__dirname, 'public')));
app.use('/uploads', express.static(path.join(__dirname, 'uploads')));

// Health & Cloud Status endpoint
app.get('/api/health', (req, res) => {
  res.json({
    status: 'ok',
    app: 'Capture Moments',
    cloud: getCloudStatus()
  });
});

// Public contact form endpoint
app.post('/api/contact', async (req, res) => {
  try {
    const { name, email, subject, message } = req.body;
    if (!name || name.trim().length < 2) {
      return res.status(400).json({ error: 'Please enter your full name.' });
    }
    if (!email || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
      return res.status(400).json({ error: 'Please enter a valid email address.' });
    }
    if (!message || message.trim().length < 10) {
      return res.status(400).json({ error: 'Message must be at least 10 characters long.' });
    }

    await logActivity('CONTACT_INQUIRY', name.trim(), `Inquiry (${subject || 'General'}): ${message.trim().slice(0, 80)}`);
    return res.json({
      message: 'Thank you for reaching out! Our concierge team will respond within 24 hours.'
    });
  } catch (err) {
    return res.status(500).json({ error: 'Could not submit inquiry. Please try again.' });
  }
});

// API Routes
app.use('/api/auth', authRoutes);
app.use('/api/categories', categoryRoutes);
app.use('/api/photographers', photographerRoutes);
app.use('/api/bookings', bookingRoutes);
app.use('/api/admin', adminRoutes);

// Multer & global error handler
app.use((err, req, res, next) => {
  if (err) {
    return res.status(err.statusCode || 400).json({ error: err.message || 'Unexpected server error.' });
  }
  return next();
});

// Fallback to index.html for unknown non-API routes
app.get('*', (req, res) => {
  if (req.path.startsWith('/api/')) {
    return res.status(404).json({ error: 'API endpoint not found.' });
  }
  return res.sendFile(path.join(__dirname, 'public', 'index.html'));
});

app.listen(PORT, () => {
  const status = getCloudStatus();
  console.log(`\n================================================`);
  console.log(`  Capture Moments is running at http://localhost:${PORT}`);
  console.log(`  Cloud Mode : ${status.mode}`);
  console.log(`  Storage    : ${status.services.s3}`);
  console.log(`  Database   : ${status.services.dynamoDB}`);
  console.log(`  Auth       : ${status.services.cognito}`);
  console.log(`================================================\n`);
});

const express = require('express');
const cors = require('cors');
const dotenv = require('dotenv');
const swaggerJsDoc = require('swagger-jsdoc');
const swaggerUi = require('swagger-ui-express');
const path = require('path');

// Load environment variables
dotenv.config();

const app = express();
const PORT = process.env.PORT || 3000;

// Middleware
app.use(cors());
app.use(express.json());

// Initialize Database connection (this triggers schema creation)
require('./models/db');

// Import routes
const authRoutes = require('./routes/authRoutes');
const adminRoutes = require('./routes/adminRoutes');
const progressRoutes = require('./routes/progressRoutes');
const authController = require('./controllers/authController');

// Swagger Documentation Configuration
const swaggerOptions = {
    swaggerDefinition: {
        openapi: '3.0.0',
        info: {
            title: 'TVK REST API Portal',
            version: '1.0.0',
            description: 'Scalable, Secure, Production-Ready REST API Backend for the TVK Platform',
            contact: {
                name: 'TVK Development Team'
            }
        },
        servers: [
            {
                url: `http://localhost:${PORT}`,
                description: 'Development Server'
            }
        ],
        components: {
            securitySchemes: {
                bearerAuth: {
                    type: 'http',
                    scheme: 'bearer',
                    bearerFormat: 'JWT'
                }
            }
        }
    },
    apis: [path.join(__dirname, 'routes', '*.js')]
};

const swaggerDocs = swaggerJsDoc(swaggerOptions);
app.use('/api-docs', swaggerUi.serve, swaggerUi.setup(swaggerDocs));

// Root route (Requirement 1)
app.get('/', (req, res) => {
    res.send('Backend Running Successfully');
});

// Compatibility routes for the legacy/direct frontend calls (so index.html works out-of-the-box!)
app.post('/login', authController.login);
app.post('/register', authController.register);

// Mount Modular REST API Routes (Requirement 6)
app.use('/api/auth', authRoutes);
app.use('/api/admin', adminRoutes);
app.use('/api/progress', progressRoutes);

// Global 404 Route Not Found Handler (Requirement 5)
app.use((req, res, next) => {
    res.status(404).json({
        error: 'Route Not Found'
    });
});

// Global Error Handler (uses custom errorHandler middleware)
const errorHandler = require('./middleware/errorHandler');
app.use(errorHandler);

// Production-ready safe listen with error handling (Requirement 3 & 4)
const server = app.listen(PORT, () => {
    console.log(`Backend server running successfully on http://localhost:${PORT}`);
    console.log(`API Documentation available at http://localhost:${PORT}/api-docs`);
}).on('error', (err) => {
    if (err.code === 'EADDRINUSE') {
        console.error(`Error: Port ${PORT} is already in use.`);
        process.exit(1);
    } else {
        console.error('Server startup error:', err.message);
        process.exit(1);
    }
});

// Handle graceful shutdown
process.on('SIGTERM', () => {
    console.log('SIGTERM signal received: closing HTTP server');
    server.close(() => {
        console.log('HTTP server closed');
    });
});

module.exports = app;

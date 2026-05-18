const bcrypt = require('bcryptjs');
const jwt = require('jsonwebtoken');
const Joi = require('joi');
const db = require('../models/db');

// Validation schemas
const registerSchema = Joi.object({
    name: Joi.string().required().messages({
        'any.required': 'Name is required'
    }),
    username: Joi.string().alphanum().min(3).max(30).required().messages({
        'any.required': 'Username is required',
        'string.min': 'Username must be at least 3 characters long'
    }),
    password: Joi.string().min(6).required().messages({
        'any.required': 'Password is required',
        'string.min': 'Password must be at least 6 characters long'
    }),
    flag: Joi.string().default('tvk2006sshj2806nmhfr10hhht10')
});

const loginSchema = Joi.object({
    username: Joi.string().required().messages({
        'any.required': 'Username is required'
    }),
    password: Joi.string().required().messages({
        'any.required': 'Password is required'
    })
});

exports.register = async (req, res, next) => {
    try {
        const { error, value } = registerSchema.validate(req.body);
        if (error) {
            return res.status(400).json({ success: false, message: error.details[0].message });
        }

        const { name, username, password, flag } = value;

        // Check if user already exists
        const existingUser = await db.get('SELECT * FROM users WHERE username = ?', [username]);
        if (existingUser) {
            return res.status(400).json({ success: false, message: 'Username is already taken' });
        }

        // Hash password
        const hashedPassword = await bcrypt.hash(password, 10);

        // Insert into database
        await db.run(
            'INSERT INTO users (name, username, password, flag) VALUES (?, ?, ?, ?)',
            [name, username, hashedPassword, flag]
        );

        return res.status(201).json({
            success: true,
            message: 'Registration Successful'
        });
    } catch (err) {
        next(err);
    }
};

exports.login = async (req, res, next) => {
    try {
        const { error, value } = loginSchema.validate(req.body);
        if (error) {
            return res.status(400).json({ success: false, message: error.details[0].message });
        }

        const { username, password } = value;

        // Fetch user from DB
        const user = await db.get('SELECT * FROM users WHERE username = ?', [username]);
        if (!user) {
            return res.status(401).json({ success: false, message: 'Invalid Login' });
        }

        // Verify password - support plaintext (for old users) or bcrypt (for new users)
        let isMatch = false;
        if (user.password === password) {
            isMatch = true;
        } else {
            isMatch = await bcrypt.compare(password, user.password).catch(() => false);
        }

        if (!isMatch) {
            return res.status(401).json({ success: false, message: 'Invalid Login' });
        }

        // Generate JWT token
        const token = jwt.sign(
            { id: user.id, username: user.username, name: user.name },
            process.env.JWT_SECRET || 'supersecret_tvk_jwt_key',
            { expiresIn: '24h' }
        );

        return res.status(200).json({
            success: true,
            message: 'Login successful',
            token,
            user: {
                id: user.id,
                name: user.name,
                username: user.username,
                flag: user.flag
            }
        });
    } catch (err) {
        next(err);
    }
};

exports.getMe = async (req, res, next) => {
    try {
        const user = await db.get('SELECT id, name, username, flag FROM users WHERE id = ?', [req.user.id]);
        if (!user) {
            return res.status(404).json({ success: false, message: 'User not found' });
        }
        return res.status(200).json({ success: true, user });
    } catch (err) {
        next(err);
    }
};

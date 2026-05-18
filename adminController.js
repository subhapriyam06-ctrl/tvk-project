const db = require('../models/db');

exports.getAllUsers = async (req, res, next) => {
    try {
        // Fetch all users
        const users = await db.query('SELECT id, name, username, flag FROM users');
        return res.status(200).json({
            success: true,
            users
        });
    } catch (err) {
        next(err);
    }
};

const db = require('../models/db');
const Joi = require('joi');

const progressUpdateSchema = Joi.object({
    moduleId: Joi.string().required(),
    completed: Joi.boolean().default(false),
    score: Joi.number().integer().min(0).default(0)
});

exports.getProgress = async (req, res, next) => {
    try {
        const userId = req.user.id;
        const progressRows = await db.query('SELECT * FROM progress WHERE user_id = ?', [userId]);
        
        return res.status(200).json({
            success: true,
            progress: progressRows.map(row => ({
                moduleId: row.module_id,
                completed: row.completed === 1,
                score: row.score
            }))
        });
    } catch (err) {
        next(err);
    }
};

exports.updateProgress = async (req, res, next) => {
    try {
        const userId = req.user.id;
        const { error, value } = progressUpdateSchema.validate(req.body);
        if (error) {
            return res.status(400).json({ success: false, message: error.details[0].message });
        }

        const { moduleId, completed, score } = value;
        const completedVal = completed ? 1 : 0;

        // Use SQLite UPSERT or REPLACE
        await db.run(
            `INSERT INTO progress (user_id, module_id, completed, score) 
             VALUES (?, ?, ?, ?) 
             ON CONFLICT(user_id, module_id) 
             DO UPDATE SET completed = excluded.completed, score = excluded.score`,
            [userId, moduleId, completedVal, score]
        );

        return res.status(200).json({
            success: true,
            message: 'Progress updated successfully'
        });
    } catch (err) {
        next(err);
    }
};

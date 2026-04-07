# Math Tracker 📚

A visual learning system for tracking elementary math mistakes. 

**Core Philosophy**: If you can draw it, you can solve it — ~70% of elementary math word problems become easier to understand with visual diagrams.

## Features

- 📸 **Photo Upload**: Upload homework photos for analysis
- 📊 **Progress Dashboard**: Track wrong answers by topic
- 📖 **Visual Lessons**: Auto-generate SVG animated explanations
- 🎯 **6 Drawing Methods**: Line segment, Venn diagram, block diagram, tree diagram, grouping diagram, table diagram

## Tech Stack

- **Backend**: Python + Flask
- **Database**: SQLite
- **Frontend**: Tailwind CSS
- **Deployment**: Vercel

## Project Structure

```
D:\edu\math-tracker\
├── api\
│   └── index.py          # Vercel serverless function
├── data\
│   └── math_tracker.db   # SQLite database
├── output\
│   ├── dashboard\        # Progress dashboards
│   └── lessons\          # Generated lessons
├── math_tracker.py       # Core database module
├── homework_processor.py # Photo processing workflow
├── lesson_generator.py   # Lesson page generator
├── dashboard_generator.py # Dashboard generator
├── SCHEMA.sql            # Database schema
├── SEED_DATA.sql         # Initial data
├── requirements.txt      # Python dependencies
└── vercel.json           # Vercel config
```

## Local Development

```bash
cd D:\edu\math-tracker

# Install dependencies
pip install -r requirements.txt

# Initialize database
python init_system.py

# Run demo
python demo.py

# Start web server
cd api && python index.py
```

## Deployment

### Vercel

1. Push to GitHub
2. Import project in Vercel
3. Deploy automatically

**Domain**: https://mathtracker.amormj.online

## Usage

1. Select a child (大宝 or 二宝)
2. Upload a homework photo
3. System analyzes and records mistakes
4. View generated lessons and dashboard

## Demo Data

- **Children**: 大宝 (🦁), 二宝 (🐰)
- **Grade**: 2 (二年级)
- **Knowledge Points**: 22 preset topics

## License

MIT

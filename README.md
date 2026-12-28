# Meowdy Brain

A location-aware personal notes and planning dashboard designed to integrate saved locations, calendar events, and nearby transit & scooter availability.

## Current Prototype
- Personal notes, tag filtering, and mood tracking (PHP + SQLite, plus an early Flask stub in `app.py`).
- Database schema in `schema.sql`.

## Planned Features
- Saved locations & location-aware notes
- Calendar integration
- Nearby transit & scooter availability (shared civic data with `meowdy_place`)

## Local Setup

```bash
mkdir -p data
sqlite3 data/meowdybrain.db < schema.sql
php -S localhost:8081
```

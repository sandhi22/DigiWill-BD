# Module 3 - Feature 11: User Check-In and Emergency Reminder

## Overview
This feature implements a user check-in system and automated emergency reminder workflow for DigiWill-BD.

## Main functionality
- Tracks user check-in activity.
- Evaluates check-in deadlines and grace periods.
- Sends reminders to users when a check-in is due or overdue.
- Alerts nominees when the configured conditions are met.
- Handles scheduled release processing.

## Backend implementation
- `backend/legacy/services.py` - Check-in evaluation, reminder, and release logic.
- `backend/legacy/views.py` - Protected endpoint for running scheduled checks.
- `backend/legacy/urls.py` - API route configuration.
- `backend/legacy/models.py` - Check-in and release-related data fields.
- `backend/legacy/management/commands/run_switch.py` - Management command.
- `backend/legacy/tests.py` - Backend tests.

## Frontend implementation
- `frontend/src/pages/Overview.jsx` - Overview and check-in interface.
- `frontend/src/components/PulseRing.jsx` - Check-in status visualization.

## Scheduled execution
The backend provides a protected endpoint for scheduled processing. Requests must include the configured `X-Cron-Secret` header.

## Project structure
This folder contains the backend and frontend project files for this feature.

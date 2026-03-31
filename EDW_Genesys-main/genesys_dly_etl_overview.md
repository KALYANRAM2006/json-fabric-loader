# Genesys Daily ETL - Overview

## Purpose
This ETL (Extract, Transform, Load) script automates the daily extraction of contact center data from the Genesys Cloud API and loads it into Oracle database tables for reporting and analytics purposes.

## What It Does

The script performs a comprehensive daily data pull from Genesys Cloud, capturing:

- **Queue Information**: All routing queues and their divisions
- **Skills**: Agent routing skills
- **Users**: Agent/user details including divisions, locations, and roles
- **Wrap-Up Codes**: Call disposition codes and their divisions
- **Conversation Details**: Complete interaction data including:
  - Conversation metadata (start/end times, direction, etc.)
  - Participant information
  - Session details (media type, protocols, recording status)
  - Metrics (quality scores, response times)
  - Segments (interaction phases and queue assignments)
- **Agent Activity**: User presence and routing status throughout the day

## Data Flow

```
Genesys Cloud API → Python Script → Oracle Database (EDWP)
```

1. **Extract**: Authenticates with Genesys Cloud and pulls data via REST API
2. **Transform**: Normalizes nested JSON structures into flat relational tables
3. **Load**: Inserts data into daily tables, then archives to history tables
4. **Notify**: Sends email confirmation with ETL statistics

## Key Features

- **Incremental Loading**: Processes yesterday's data daily
- **Automatic Schema Creation**: Dynamically creates Oracle tables if they don't exist
- **Data Normalization**: Flattens complex nested JSON into relational format
- **Duplicate Prevention**: Uses DISTINCT to avoid duplicate records in history tables
- **Error Handling**: Continues processing even if individual operations fail
- **Performance Tracking**: Measures and reports execution time
- **Email Notifications**: Sends success confirmation to stakeholders

## Target Tables

### Daily Tables (Truncated and Reloaded)
- `GENESYS_QUEUE_DLY`
- `GENESYS_CONVERSATIONS_DLY`
- `GENESYS_CONVERSATIONS_PARTICIPANTS_DLY`
- `GENESYS_CONVERSATIONS_PARTICIPANTS_SESS_DLY`
- `GENESYS_CONVERSATIONS_PARTICIPANTS_SESS_METRICS_DLY`
- `GENESYS_CONVERSATIONS_PARTICIPANTS_SESS_SEGMENTS_DLY`
- `GENESYS_WRAPUP_CODES`
- `GENESYS_WRAPUP_CODES_DIVISION`
- `GENESYS_SKILLS_DAILY`
- `GENESYS_USER_PRESENCE_DLY`
- `GENESYS_USER_ROUTING_DLY`

### History Tables (Append-Only)
All daily tables have corresponding `_HISTORY` tables for long-term data retention.

### Transformed View Tables
- `GENESYS_CONVERSATIONS_HISTORY_VW_TBL`
- `GENESYS_CONVERSATIONS_PARTICIPANTS_SESS_METRICS_HISTORY_VW_TBL`
- `GENESYS_USER_PRESENCE_HISTORY_VW_TBL`

## Schedule
Designed to run daily, processing the previous day's data (yesterday 7:00 AM to today 7:00 AM).

## Prerequisites

- **Environment Variables**:
  - `DB_CLIENT_UNAME`: Oracle database username
  - `DB_CLIENT_PWD`: Oracle database password
  - `GENESYS_API`: Genesys Cloud API base64-encoded credentials

- **Database**: Oracle EDWP connection (esuedwdbp-cl.csmc.edu:1533/EDWP)
- **Network**: Access to Genesys Cloud API (usw2.pure.cloud region)

## Output
- Data loaded into Oracle APPL_CLIENT schema
- Email notification sent to stakeholders with:
  - ETL run statistics
  - Date range processed
  - Execution time
  - Success confirmation

## Typical Execution Time
Varies based on data volume, typically completes within several minutes to an hour depending on conversation volume.

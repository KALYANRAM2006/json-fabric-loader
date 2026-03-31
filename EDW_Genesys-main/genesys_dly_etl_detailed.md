# Genesys Daily ETL - Detailed Technical Documentation

## Table of Contents
1. [Overview](#overview)
2. [Architecture](#architecture)
3. [Utility Functions](#utility-functions)
4. [Main Process Flow](#main-process-flow)
5. [Data Extraction Details](#data-extraction-details)
6. [Data Transformation](#data-transformation)
7. [Database Operations](#database-operations)
8. [Error Handling](#error-handling)
9. [Configuration](#configuration)

---

## Overview

**Script**: `genesys_dly_etl.py`

**Purpose**: Daily ETL pipeline for extracting Genesys Cloud contact center data and loading it into Oracle Enterprise Data Warehouse (EDWP).

**Technology Stack**:
- Python 3.x
- Oracle Database (oracledb/cx_Oracle)
- Genesys Cloud REST API
- pandas/numpy for data manipulation

---

## Architecture

### High-Level Process Flow

```
┌─────────────────────┐
│ Authentication      │
│ (OAuth 2.0)        │
└──────────┬──────────┘
           │
┌──────────▼──────────┐
│ Data Extraction     │
│ - Queues           │
│ - Skills           │
│ - Users            │
│ - Wrap-up Codes    │
│ - Conversations    │
│ - User Activity    │
└──────────┬──────────┘
           │
┌──────────▼──────────┐
│ Data Transformation │
│ - JSON Flattening  │
│ - Normalization    │
│ - Type Conversion  │
└──────────┬──────────┘
           │
┌──────────▼──────────┐
│ Database Loading    │
│ - Daily Tables     │
│ - History Tables   │
│ - View Tables      │
└──────────┬──────────┘
           │
┌──────────▼──────────┐
│ Email Notification  │
└─────────────────────┘
```

---

## Utility Functions

### 1. `create_insert_stmt(tname, df)`
**Purpose**: Dynamically generates Oracle CREATE TABLE and INSERT statements from a pandas DataFrame.

**Parameters**:
- `tname` (str): Table name
- `df` (DataFrame): Source data

**Returns**: Tuple of (CREATE statement, INSERT statement)

**Features**:
- Sanitizes column names (removes special characters, limits to 30 chars)
- Handles reserved words (e.g., 'GROUP' → 'GROUP_')
- All columns created as VARCHAR2(4000)
- Generates parameterized INSERT statements with bind variables

**Example Output**:
```sql
CREATE TABLE GENESYS_QUEUE_DLY (
  id VARCHAR2(4000),
  name VARCHAR2(4000),
  division_name VARCHAR2(4000)
)

INSERT INTO GENESYS_QUEUE_DLY (id, name, division_name)
VALUES (:id, :name, :division_name)
```

---

### 2. `chunk_list(lst, chunk_size)`
**Purpose**: Generator function to split large lists into smaller chunks.

**Use Case**: Batch processing of large datasets to avoid memory issues.

---

### 3. `dataset(Connection, Query)`
**Purpose**: Executes a SQL query and returns results as a pandas DataFrame.

**Parameters**:
- `Connection`: Oracle connection object
- `Query` (str): SQL query to execute

**Returns**: DataFrame with query results

**Features**:
- Auto-extracts column names from cursor description
- Properly closes cursor in finally block

---

### 4. `col_type_map(ctype)`
**Purpose**: Maps pandas data types to Oracle data types (not actively used in current implementation).

---

### 5. `exec_Oracle_stmt(con, stmt, many, listofvals)`
**Purpose**: Executes Oracle SQL statements with optional batch execution.

**Parameters**:
- `con`: Oracle connection
- `stmt` (str): SQL statement
- `many` (bool): True for executemany (batch), False for single execute
- `listofvals`: List of values for batch insert

**Usage**:
```python
# Single statement
exec_Oracle_stmt(conp, "TRUNCATE TABLE GENESYS_QUEUE_DLY", False, '')

# Batch insert
exec_Oracle_stmt(conp, insert_stmt, True, listofvals)
```

---

### 6. `flatten_dict(d, parent_key='', sep='.')`
**Purpose**: Recursively flattens nested dictionaries and lists into a single-level dictionary.

**Example**:
```python
Input: {'user': {'name': 'John', 'address': {'city': 'LA'}}}
Output: {'user.name': 'John', 'user.address.city': 'LA'}
```

---

### 7. `ensure_columns(df, columns)`
**Purpose**: Ensures DataFrame has all specified columns, adding missing ones as None.

**Use Case**: Handling inconsistent API responses where some fields may be missing.

---

### 8. `sendEmail2(from_email, to_email, subject, body, attach=[], images=[], cc='')`
**Purpose**: Sends HTML email with optional attachments and embedded images.

**Parameters**:
- `from_email`: Sender address
- `to_email`: Recipient address(es)
- `subject`: Email subject
- `body`: HTML body content
- `attach`: List of file paths to attach
- `images`: List of image paths to embed
- `cc`: CC recipients

**SMTP Server**: csaltr.csmc.edu

---

## Main Process Flow

### Phase 1: Authentication & Setup

```python
# Lines 182-206
```

**Steps**:
1. Establishes Oracle database connection using environment variables
2. Authenticates with Genesys Cloud API using OAuth 2.0 client credentials flow
3. Retrieves access token for subsequent API calls

**API Endpoint**: `https://login.usw2.pure.cloud/oauth/token`

**Headers**:
- Authorization: Basic {base64_credentials}
- Content-Type: application/x-www-form-urlencoded

---

### Phase 2: Date Range Configuration

```python
# Lines 221-232
```

**Logic**:
- Processes yesterday's data (yesterday 7:00 AM to today 7:00 AM)
- Format: `YYYY-MM-DDTHH:MM:SS.000Z`
- Example: `2026-03-09T07:00:00.000Z/2026-03-10T07:00:00.000Z`

---

### Phase 3: Data Extraction

#### 3.1 Queue Extraction (Lines 282-312)

**API Endpoint**: `GET /api/v2/routing/queues?pageSize=200`

**Process**:
1. Fetches all routing queues
2. Flattens nested structure
3. Extracts: id, name, division_name
4. Creates/truncates `GENESYS_QUEUE_DLY` table
5. Inserts queue data

---

#### 3.2 Skills Extraction (Lines 320-354)

**Function**: `get_all_skills(access_token)`

**API Endpoint**: `GET /api/v2/routing/skills?pageSize=200`

**Process**:
1. Fetches all routing skills
2. Loads into `GENESYS_SKILLS_DAILY`
3. Merges new skills into `GENESYS_SKILLS` master table (upsert logic)

**SQL Logic**:
```sql
INSERT INTO GENESYS_SKILLS
SELECT * FROM GENESYS_SKILLS_DAILY a
WHERE NOT EXISTS (
  SELECT 1 FROM GENESYS_SKILLS b
  WHERE a.id = b.id
)
```

---

#### 3.3 Users Extraction (Lines 357-452)

**Function**: `get_all_users(access_token)`

**API Endpoint**: `GET /api/v2/users?pageSize=500`

**Transformation Function**: `normalize_users_data(response_json)`

**Normalized Tables**:
1. **users_df**: userId, name, email, username, department, divisionId, locationId
2. **divisions_df**: divisionId, divisionName
3. **locations_df**: locationId, locationName
4. **roles_df**: roleId, roleName
5. **user_roles_df**: userId, roleId (many-to-many)

**Current Implementation**: Only loads users_df to `GENESYS_USERS_DLY`

**Upsert Logic**: Inserts only new users into `GENESYS_USERS` master table

---

#### 3.4 Wrap-Up Codes Extraction (Lines 454-544)

**Function**: `get_all_wrapupcodes(access_token)`

**API Endpoint**: `GET /api/v2/routing/wrapupcodes?pageSize=250`

**Transformation Function**: `normalize_wrapupcodes_data(response_json)`

**Tables Created**:
1. `GENESYS_WRAPUP_CODES`: Main wrap-up code data
2. `GENESYS_WRAPUP_CODES_DIVISION`: Division associations

**Fields Extracted**:
- wrapupcodeId, name, divisionId, description
- dateCreated, dateModified, createdBy, modifiedBy, selfUri

---

#### 3.5 Conversations Extraction (Lines 546-720)

**Most Complex Process - Multi-Step Async Job**

##### Step 1: Create Async Job
**API Endpoint**: `POST /api/v2/analytics/conversations/details/jobs`

**Payload Structure**:
```json
{
  "interval": "2026-03-09T07:00:00.000Z/2026-03-10T07:00:00.000Z",
  "order": "asc",
  "orderBy": "conversationStart",
  "paging": {
    "pageSize": 100,
    "pageNumber": 1
  },
  "segmentFilters": [
    {
      "type": "and",
      "predicates": [
        {
          "type": "dimension",
          "dimension": "queueId",
          "operator": "matches",
          "value": "{queue_id}"
        }
      ]
    }
  ]
}
```

##### Step 2: Poll Job Status
**API Endpoint**: `GET /api/v2/analytics/conversations/details/jobs/{job_id}`

**States**: FULFILLED, FAILED, CANCELLED, EXPIRED

**Polling Interval**: 5 seconds

##### Step 3: Fetch Results with Pagination
**API Endpoint**: `GET /api/v2/analytics/conversations/details/jobs/{job_id}/results?cursor={cursor}`

**Process**:
- Fetches all pages using cursor-based pagination
- Combines all conversations into single dataset
- Calls `normalize_conversations_data()` to transform

##### Step 4: Data Normalization
**Function**: `normalize_conversations_data(response_json)`

**Returns 5 DataFrames**:

1. **conversations_df**:
   - conversationEnd, conversationId, conversationStart
   - divisionIds, mediaStatsMinConversationMos
   - mediaStatsMinConversationRFactor, originatingDirection
   - queueid (added)

2. **participants_df**:
   - externalContactId, participantId, participantName
   - purpose, conversationId, userId

3. **sessions_df**:
   - ani, direction, dnis, edgeId, mediaType
   - protocolCallId, provider, recording
   - remoteNameDisplayable, requestedRoutings
   - sessionDnis, sessionId, mediaEndpointStats
   - metrics, participantId, conversationId
   - peerId, activeSkillIds

4. **segments_df**:
   - conference, segmentEnd, segmentStart, segmentType
   - sessionId, participantId, conversationId
   - disconnectType, queueId, wrapUpCode, errorCode

5. **metrics_df**:
   - conversationId, participantId, sessionId
   - metric-specific fields (emitDate, name, value, etc.)

**Hierarchical Relationship**:
```
Conversation (1)
  └─> Participants (N)
       └─> Sessions (N)
            ├─> Segments (N)
            └─> Metrics (N)
```

##### Step 5: Load to Oracle
Each DataFrame loaded into its respective daily table:
- `GENESYS_CONVERSATIONS_DLY`
- `GENESYS_CONVERSATIONS_PARTICIPANTS_DLY`
- `GENESYS_CONVERSATIONS_PARTICIPANTS_SESS_DLY`
- `GENESYS_CONVERSATIONS_PARTICIPANTS_SESS_SEGMENTS_DLY`
- `GENESYS_CONVERSATIONS_PARTICIPANTS_SESS_METRICS_DLY`

**Note**: Process repeats for EACH queue in the queue list

---

#### 3.6 User Activity Extraction (Lines 728-830)

**Purpose**: Captures agent presence and routing status throughout the day

##### Functions:
1. **`start_async_job(interval)`**: Creates async job for user details
2. **`wait_for_job_fulfillment(job_id)`**: Polls job until complete
3. **`fetch_all_results(job_id)`**: Fetches all paginated results
4. **`normalize_user_details_to_dataframes(user_data)`**: Transforms data

**API Endpoints**:
- `POST /api/v2/analytics/users/details/jobs`
- `GET /api/v2/analytics/users/details/jobs/{job_id}`
- `GET /api/v2/analytics/users/details/jobs/{job_id}/results`

**Output DataFrames**:

1. **presence_df** (`GENESYS_USER_PRESENCE_DLY`):
   - userId, startTime, endTime
   - systemPresence, organizationPresenceId

2. **routing_df** (`GENESYS_USER_ROUTING_DLY`):
   - userId, startTime, endTime
   - routingStatus

---

### Phase 4: History Archival (Lines 832-845)

**Process**: Appends daily data to history tables

```python
dailytableist = [
    'GENESYS_CONVERSATIONS_DLY',
    'GENESYS_CONVERSATIONS_PARTICIPANTS_DLY',
    'GENESYS_CONVERSATIONS_PARTICIPANTS_SESS_DLY',
    'GENESYS_CONVERSATIONS_PARTICIPANTS_SESS_METRICS_DLY',
    'GENESYS_CONVERSATIONS_PARTICIPANTS_SESS_SEGMENTS_DLY',
    'GENESYS_USER_PRESENCE_DLY',
    'GENESYS_USER_ROUTING_DLY'
]

# For each daily table
INSERT INTO {table}_HISTORY
SELECT DISTINCT * FROM {table}_DLY
```

**Note**: DISTINCT prevents duplicate records on re-runs

---

### Phase 5: Transformed View Population (Lines 841-845)

**Process**: Populates pre-transformed view tables

```python
dailytransformtableist = [
    'GENESYS_CONVERSATIONS_DLY_VW',
    'GENESYS_CONVERSATIONS_PARTICIPANTS_SESS_METRICS_DLY_VW',
    'GENESYS_USER_PRESENCE_DLY_VW'
]

INSERT INTO {table}_HISTORY_VW_TBL
SELECT DISTINCT * FROM {table}
```

---

### Phase 6: Data Cleansing (Lines 849-850)

**Special Update**: Cleans activeSkillIds field

```sql
UPDATE APPL_CLIENT.GENESYS_CONVERSATIONS_PARTICIPANTS_SESS_HISTORY
SET ACTIVESKILLIDS = REGEXP_REPLACE(ACTIVESKILLIDS, '\[.*?\]', '')
WHERE activeskillids IS NOT NULL
```

**Purpose**: Removes array brackets from skill IDs string representation

---

### Phase 7: Email Notification (Lines 853-872)

**Process**:
1. Queries `genesys_etl_dly_run_stats` for ETL statistics
2. Converts DataFrame to HTML table
3. Constructs HTML email body with:
   - Success message
   - Statistics table
   - Date range processed
   - Execution time
4. Sends email to stakeholders

**Recipients**:
- To: Kazu.Shimasaki@cshs.org, Lily.Chen2@cshs.org
- CC: groupeisdwprod@cshs.org
- From: groupeisdwprod@cshs.org

---

## Data Transformation

### JSON Flattening Strategy

**Challenge**: Genesys API returns deeply nested JSON structures

**Solution**: Multi-level flattening approach

**Example - Conversations Structure**:
```json
{
  "conversations": [
    {
      "conversationId": "abc123",
      "participants": [
        {
          "participantId": "p1",
          "sessions": [
            {
              "sessionId": "s1",
              "segments": [
                {"segmentType": "interact", ...}
              ],
              "metrics": [
                {"name": "tAnswered", "value": 5000, ...}
              ]
            }
          ]
        }
      ]
    }
  ]
}
```

**Transformation Result**:
- 1 row in conversations_df
- 1 row in participants_df (with conversationId FK)
- 1 row in sessions_df (with participantId, conversationId FKs)
- N rows in segments_df (with sessionId, participantId, conversationId FKs)
- N rows in metrics_df (with sessionId, participantId, conversationId FKs)

---

### Data Type Handling

**All Oracle Columns**: VARCHAR2(4000)

**Rationale**:
- Flexible schema for varying data formats
- Avoids type conversion errors
- Downstream views/transforms handle typing

**NULL Handling**:
```python
df_N = df.replace({pd.NA: '', pd.NaT: '', float('nan'): ''})
```
Replaces all NULL variants with empty strings

---

## Database Operations

### Connection Details
- **Host**: esuedwdbp-cl.csmc.edu
- **Port**: 1533
- **Service**: EDWP
- **Schema**: APPL_CLIENT (implied)

### Table Naming Convention
- **Daily Tables**: `*_DLY` - Truncated and reloaded daily
- **History Tables**: `*_HISTORY` - Append-only, long-term storage
- **Master Tables**: No suffix (e.g., `GENESYS_USERS`) - Slowly changing dimensions
- **View Tables**: `*_VW` - Views for transformed data
- **View History Tables**: `*_HISTORY_VW_TBL` - Materialized transformed data

### Transaction Management
- Auto-commit after each `exec_Oracle_stmt()` call
- Explicit `conp.commit()` after data cleansing updates

---

## Error Handling

### Strategy: Continue on Non-Critical Errors

**Table Creation Errors** (Expected):
```python
try:
    exec_Oracle_stmt(conp, createstmt, False, '')
except Exception as e:
    print(e)
    print('Table already exists')
```
- Tables typically exist from prior runs
- Failure to create is non-blocking

**User/Skill Upsert Errors**:
```python
try:
    exec_Oracle_stmt(conp, instmt, '', '')
except Exception as e:
    print(f'There is an error inserting to the genesys_users...')
```
- Logs error but continues processing

**API Request Errors**:
```python
if response.status_code == 200:
    # Process data
else:
    raise Exception(f"Failed to fetch: {response.status_code} - {response.text}")
```
- Raises exception for API failures
- Halts processing for that entity

### Logging
- Primarily uses `print()` statements
- No structured logging framework
- Output captured by scheduler/orchestration tool

---

## Configuration

### Environment Variables
**Required in `.env` file**:
```
DB_CLIENT_UNAME=<oracle_username>
DB_CLIENT_PWD=<oracle_password>
GENESYS_API=<base64_encoded_genesys_credentials>
```

### Genesys API Configuration
- **Region**: US West 2 (usw2.pure.cloud)
- **Auth Method**: OAuth 2.0 Client Credentials
- **API Version**: v2

### Page Sizes
- **Queues**: 200
- **Skills**: 200
- **Users**: 500
- **Wrap-up Codes**: 250
- **Conversations**: 100 per page (paginated)
- **User Details**: 200

### Timing Configuration
- **Date Range**: Yesterday 7:00 AM to Today 7:00 AM
- **Timezone**: UTC (Z suffix)
- **Polling Interval**: 5 seconds for async jobs

---

## Performance Considerations

### Bottlenecks
1. **Queue-by-Queue Processing**: Conversations extracted serially for each queue
2. **API Rate Limits**: Not explicitly handled (relies on Genesys throttling)
3. **Large Batch Inserts**: executemany() for bulk inserts

### Optimization Opportunities
1. **Parallel Queue Processing**: Use threading/multiprocessing
2. **Connection Pooling**: Reuse Oracle connections
3. **Incremental Loading**: Track last processed timestamp
4. **Batch Size Tuning**: Adjust page sizes based on volume

---

## Dependencies

```python
# Core
datetime, time
json, os, sys, re

# HTTP
requests

# Data Processing
pandas
numpy
dateutil

# Database
oracledb (cx_Oracle)

# Email
smtplib
email (encoders, Message, MIME*)

# Configuration
dotenv
```

---

## Maintenance Notes

### Daily Monitoring
- Check email notifications for successful runs
- Monitor execution time trends
- Verify record counts in history tables

### Troubleshooting
1. **Authentication Failures**: Verify GENESYS_API env var and credentials
2. **Database Connection Issues**: Check EDWP availability and credentials
3. **Missing Data**: Verify Genesys API permissions and queue access
4. **Slow Performance**: Check queue count and conversation volumes

### Schema Evolution
- Add new columns by modifying `ensure_columns()` calls
- Update `normalize_*` functions for new API fields
- Recreate tables if major schema changes needed

---

## Key Dates & Modifications

**Line 254**: Added `activeSkillIds` field - 06/23/2025

**Line 834**: Added DISTINCT to prevent duplicates - 07/21/2025

**Lines 840-852**: Added transformed view tables and data cleansing - 08/25/2025

---

## Summary

This ETL pipeline is a comprehensive solution for daily Genesys Cloud data integration, handling:
- 11 different entity types
- Multiple API patterns (REST, async jobs, pagination)
- Complex nested JSON normalization
- Incremental and full refresh patterns
- Automated notifications

**Critical Success Factors**:
- Stable Genesys API credentials
- Oracle database availability
- Sufficient API rate limits
- Network connectivity to both systems

# Genesys ETL Configuration Comparison

## Based on genesys_dly_etl_detailed.md

This document compares the old Python ETL tables with the new Universal JSON Loader configs.

---

## ✅ Tables Already Configured

| Old Python Table | Config Name | Config File | Status |
|------------------|-------------|-------------|--------|
| GENESYS_QUEUE_DLY | GENESYS_QUEUE | genesys_all_configs_auto_id.sql | ✅ Complete |
| GENESYS_SKILLS_DAILY | GENESYS_SKILLS | genesys_all_configs_auto_id.sql | ✅ Complete |
| GENESYS_USERS_DLY | GENESYS_USERS | genesys_all_configs_auto_id.sql | ✅ Complete |
| GENESYS_WRAPUP_CODES | GENESYS_WRAPUP_CODES | genesys_all_configs_auto_id.sql | ✅ Complete |
| GENESYS_WRAPUP_CODES_DIVISION | GENESYS_WRAPUP_CODES_DIVISION | genesys_all_configs_auto_id.sql | ✅ Complete |
| GENESYS_CONVERSATIONS_DLY | GENESYS_CONVERSATIONS | genesys_all_configs_auto_id.sql | ✅ Complete |
| GENESYS_CONVERSATIONS_PARTICIPANTS_DLY | GENESYS_CONVERSATIONS_PARTICIPANTS | genesys_all_configs_auto_id.sql | ✅ Complete |
| GENESYS_CONVERSATIONS_PARTICIPANTS_SESS_DLY | GENESYS_CONVERSATIONS_SESS | genesys_all_configs_auto_id.sql | ✅ Complete |
| GENESYS_CONVERSATIONS_PARTICIPANTS_SESS_METRICS_DLY | GENESYS_CONVERSATIONS_SESS_METRICS | genesys_all_configs_auto_id.sql | ✅ Complete |
| GENESYS_CONVERSATIONS_PARTICIPANTS_SESS_SEGMENTS_DLY | GENESYS_CONVERSATIONS_SESS_SEGMENTS | genesys_all_configs_auto_id.sql | ✅ Complete |
| GENESYS_USER_PRESENCE_DLY | GENESYS_USER_PRESENCE | genesys_all_configs_auto_id.sql | ✅ Complete |
| GENESYS_USER_ROUTING_DLY | GENESYS_USER_ROUTING | genesys_all_configs_auto_id.sql | ✅ Complete |

---

## 🆕 Additional Table Variant (from Python code)

| Old Python Table | Notes |
|------------------|-------|
| GENESYS_CONVERSATIONS_PARTICIPANTS_SESS_v2_DLY | Same as SESS_DLY but with **queue_id** field added |

### GENESYS_CONVERSATIONS_PARTICIPANTS_SESS_v2_DLY

**Purpose**: Line 661-672 in Python code - stores session data WITH queue_id

**Difference from v1**:
- v1 (SESS_DLY): No queue_id
- v2 (SESS_v2_DLY): Includes queue_id field

**Python Code**:
```python
sessions_v2_df = sessions_df.copy()
sessions_v2_df['queue_id'] = queue_id
```

**Status**: ⚠️ NOT YET CONFIGURED

---

## 📊 Detailed Field Mapping from Documentation

### 1. GENESYS_QUEUE ✅
**Source**: GET /api/v2/routing/queues?pageSize=200
**JSON Structure**: `$.entities[*]`

| Column | JSON Path | Type |
|--------|-----------|------|
| ID | $.entities[*].id | STRING |
| NAME | $.entities[*].name | STRING |
| DIVISION_NAME | $.entities[*].division.name | STRING |

---

### 2. GENESYS_SKILLS ✅
**Source**: GET /api/v2/routing/skills?pageSize=200
**JSON Structure**: `$.entities[*]`

| Column | JSON Path | Type |
|--------|-----------|------|
| ID | $.entities[*].id | STRING |
| NAME | $.entities[*].name | STRING |
| STATE | $.entities[*].state | STRING |
| VERSION | $.entities[*].version | INT |
| SELFURI | $.entities[*].selfUri | STRING |

---

### 3. GENESYS_USERS ✅
**Source**: GET /api/v2/users?pageSize=500
**JSON Structure**: `$.entities[*]`

| Column | JSON Path | Type |
|--------|-----------|------|
| USERID | $.entities[*].id | STRING |
| NAME | $.entities[*].name | STRING |
| EMAIL | $.entities[*].email | STRING |
| USERNAME | $.entities[*].username | STRING |
| DEPARTMENT | $.entities[*].department | STRING |
| DIVISIONID | $.entities[*].division.id | STRING |
| LOCATIONID | $.entities[*].location.id | STRING |

---

### 4. GENESYS_WRAPUP_CODES ✅
**Source**: GET /api/v2/routing/wrapupcodes?pageSize=250
**JSON Structure**: `$.entities[*]`

| Column | JSON Path | Type |
|--------|-----------|------|
| WRAPUPCODEID | $.entities[*].id | STRING |
| NAME | $.entities[*].name | STRING |
| DIVISIONID | $.entities[*].division.id | STRING |
| DESCRIPTION | $.entities[*].description | STRING |
| DATECREATED | $.entities[*].dateCreated | TIMESTAMP |
| DATEMODIFIED | $.entities[*].dateModified | TIMESTAMP |
| CREATEDBY | $.entities[*].createdBy | STRING |
| MODIFIEDBY | $.entities[*].modifiedBy | STRING |
| SELFURI | $.entities[*].selfUri | STRING |

---

### 5. GENESYS_WRAPUP_CODES_DIVISION ✅
**Source**: Same API, different extraction
**JSON Structure**: `$.entities[*].division`

| Column | JSON Path | Type |
|--------|-----------|------|
| WRAPUPCODEID | $.entities[*].id | STRING |
| DIVISIONID | $.entities[*].division.id | STRING |
| DIVISIONNAME | $.entities[*].division.name | STRING |

---

### 6. GENESYS_CONVERSATIONS ✅
**Source**: POST /api/v2/analytics/conversations/details/jobs (async)
**JSON Structure**: `$.conversations[*]`

| Column | JSON Path | Type |
|--------|-----------|------|
| conversationEnd | $.conversations[*].conversationEnd | TIMESTAMP |
| conversationId | $.conversations[*].conversationId | STRING |
| conversationStart | $.conversations[*].conversationStart | TIMESTAMP |
| divisionIds | $.conversations[*].divisionIds | ARRAY<STRING> |
| mediaStatsMinConversationMos | $.conversations[*].mediaStatsMinConversationMos | DOUBLE |
| mediaStatsMinConversationRFactor | $.conversations[*].mediaStatsMinConversationRFactor | DOUBLE |
| originatingDirection | $.conversations[*].originatingDirection | STRING |
| conferenceStart | $.conversations[*].conferenceStart | TIMESTAMP |
| queueid | *(Added in Python)* | STRING |

**Note**: queueid is added by Python code, not from API

---

### 7. GENESYS_CONVERSATIONS_PARTICIPANTS ✅
**JSON Structure**: `$.conversations[*].participants[*]`

| Column | JSON Path | Type |
|--------|-----------|------|
| externalContactId | $.conversations[*].participants[*].externalContactId | STRING |
| participantId | $.conversations[*].participants[*].participantId | STRING |
| participantName | $.conversations[*].participants[*].participantName | STRING |
| purpose | $.conversations[*].participants[*].purpose | STRING |
| conversationId | $.conversations[*].conversationId | STRING |
| userId | $.conversations[*].participants[*].userId | STRING |

---

### 8. GENESYS_CONVERSATIONS_SESS ✅
**JSON Structure**: `$.conversations[*].participants[*].sessions[*]`

| Column | JSON Path | Type |
|--------|-----------|------|
| ani | $.conversations[*].participants[*].sessions[*].ani | STRING |
| direction | $.conversations[*].participants[*].sessions[*].direction | STRING |
| dnis | $.conversations[*].participants[*].sessions[*].dnis | STRING |
| edgeId | $.conversations[*].participants[*].sessions[*].edgeId | STRING |
| mediaType | $.conversations[*].participants[*].sessions[*].mediaType | STRING |
| protocolCallId | $.conversations[*].participants[*].sessions[*].protocolCallId | STRING |
| provider | $.conversations[*].participants[*].sessions[*].provider | STRING |
| recording | $.conversations[*].participants[*].sessions[*].recording | BOOLEAN |
| sessionDnis | $.conversations[*].participants[*].sessions[*].sessionDnis | STRING |
| sessionId | $.conversations[*].participants[*].sessions[*].sessionId | STRING |
| participantId | $.conversations[*].participants[*].participantId | STRING |
| conversationId | $.conversations[*].conversationId | STRING |
| activeSkillIds | $.conversations[*].participants[*].sessions[*].activeSkillIds | ARRAY<STRING> |

---

### 9. ⚠️ GENESYS_CONVERSATIONS_SESS_v2 (MISSING CONFIG)
**Same as GENESYS_CONVERSATIONS_SESS but with queue_id added**

**Additional Column**:
| Column | Source | Type |
|--------|--------|------|
| queue_id | Added by Python (from loop context) | STRING |

**Why v2 exists**: Python code loops through queues and adds queue_id to track which queue each session belongs to.

---

### 10. GENESYS_CONVERSATIONS_SESS_SEGMENTS ✅
**JSON Structure**: `$.conversations[*].participants[*].sessions[*].segments[*]`

| Column | JSON Path | Type |
|--------|-----------|------|
| conference | $.conversations[*].participants[*].sessions[*].segments[*].conference | BOOLEAN |
| segmentEnd | $.conversations[*].participants[*].sessions[*].segments[*].segmentEnd | TIMESTAMP |
| segmentStart | $.conversations[*].participants[*].sessions[*].segments[*].segmentStart | TIMESTAMP |
| segmentType | $.conversations[*].participants[*].sessions[*].segments[*].segmentType | STRING |
| sessionId | $.conversations[*].participants[*].sessions[*].sessionId | STRING |
| participantId | $.conversations[*].participants[*].participantId | STRING |
| conversationId | $.conversations[*].conversationId | STRING |
| disconnectType | $.conversations[*].participants[*].sessions[*].segments[*].disconnectType | STRING |
| queueId | $.conversations[*].participants[*].sessions[*].segments[*].queueId | STRING |
| wrapUpCode | $.conversations[*].participants[*].sessions[*].segments[*].wrapUpCode | STRING |
| errorCode | $.conversations[*].participants[*].sessions[*].segments[*].errorCode | STRING |

---

### 11. GENESYS_CONVERSATIONS_SESS_METRICS ✅
**JSON Structure**: `$.conversations[*].participants[*].sessions[*].metrics[*]`

| Column | JSON Path | Type |
|--------|-----------|------|
| conversationId | $.conversations[*].conversationId | STRING |
| participantId | $.conversations[*].participants[*].participantId | STRING |
| sessionId | $.conversations[*].participants[*].sessions[*].sessionId | STRING |
| name | $.conversations[*].participants[*].sessions[*].metrics[*].name | STRING |
| value | $.conversations[*].participants[*].sessions[*].metrics[*].value | DOUBLE |
| emitDate | $.conversations[*].participants[*].sessions[*].metrics[*].emitDate | TIMESTAMP |

---

### 12. GENESYS_USER_PRESENCE ✅
**Source**: POST /api/v2/analytics/users/details/jobs (async)
**JSON Structure**: `$.userDetails[*].primaryPresence[*]`

| Column | JSON Path | Type |
|--------|-----------|------|
| userId | $.userDetails[*].userId | STRING |
| startTime | $.userDetails[*].primaryPresence[*].startTime | TIMESTAMP |
| endTime | $.userDetails[*].primaryPresence[*].endTime | TIMESTAMP |
| systemPresence | $.userDetails[*].primaryPresence[*].systemPresence | STRING |
| organizationPresenceId | $.userDetails[*].primaryPresence[*].organizationPresenceId | STRING |

---

### 13. GENESYS_USER_ROUTING ✅
**JSON Structure**: `$.userDetails[*].routingStatus[*]`

| Column | JSON Path | Type |
|--------|-----------|------|
| userId | $.userDetails[*].userId | STRING |
| startTime | $.userDetails[*].routingStatus[*].startTime | TIMESTAMP |
| endTime | $.userDetails[*].routingStatus[*].endTime | TIMESTAMP |
| routingStatus | $.userDetails[*].routingStatus[*].routingStatus | STRING |

---

## 🔍 Key Differences Between Python ETL and Universal Loader

### 1. Queue-Specific Processing
**Python ETL**:
- Loops through each queue
- Adds queue_id to conversations and sessions data
- Creates SESS_v2_DLY variant with queue_id

**Universal Loader**:
- Processes all conversations from single JSON file
- Queue context must be in the JSON already or added via source file organization

### 2. Data Cleansing
**Python ETL** (Line 849-850):
```sql
UPDATE GENESYS_CONVERSATIONS_PARTICIPANTS_SESS_HISTORY
SET ACTIVESKILLIDS = REGEXP_REPLACE(ACTIVESKILLIDS, '\[.*?\]', '')
WHERE activeskillids IS NOT NULL
```

**Universal Loader**:
- No post-load cleansing
- Consider adding as custom_transforms or post-processing view

### 3. History Table Population
**Python ETL**:
- Automatically appends daily tables to history tables
- Uses DISTINCT to prevent duplicates

**Universal Loader**:
- Loads directly to target table
- History archival would be separate process

---

## 🎯 Recommendations

### ✅ Already Complete
All 12 main tables from the Python ETL are configured in `genesys_all_configs_auto_id.sql`.

### ⚠️ Missing Configuration
**GENESYS_CONVERSATIONS_SESS_v2** - Need to create this if queue_id tracking is required

### 💡 Additional Considerations

1. **Queue ID Context**:
   - Option A: Organize JSON files by queue (Files/Genesys/conversations/{queue_id}/*.json)
   - Option B: Add queue_id field in JSON at source
   - Option C: Create separate config per queue with custom WHERE clause

2. **Data Cleansing**:
   - Add custom_transforms in config for activeSkillIds cleaning
   - OR create post-processing view/table

3. **History Management**:
   - Create separate notebook/pipeline for daily → history archival
   - OR use load_mode: 'append' and never truncate target tables

4. **Missing Fields**:
   - GENESYS_CONVERSATIONS.queueid - added by Python, not in JSON
   - GENESYS_CONVERSATIONS_SESS_v2.queue_id - added by Python loop

---

## 📦 Summary

| Category | Count | Status |
|----------|-------|--------|
| Total Python Tables | 13 | - |
| Configured in Universal Loader | 12 | ✅ |
| Missing Configs | 1 | ⚠️ SESS_v2 |
| Additional Setup Needed | 2 | History archival, Data cleansing |

**Conclusion**: 92% complete. Only SESS_v2 variant missing, which may not be needed if queue context is preserved differently in the new approach.

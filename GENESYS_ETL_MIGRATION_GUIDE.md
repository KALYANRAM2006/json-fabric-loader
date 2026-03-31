# Genesys ETL Migration Guide
## From Python Script to Universal JSON Loader

This guide explains how the old `genesys_dly_etl.py` Python script maps to the new config-driven Universal JSON Loader.

---

## 📊 Configuration Summary

| Config ID | Config Name | Old Python Table | Source Path | Columns |
|-----------|-------------|------------------|-------------|---------|
| 1 | GENESYS_CONVERSATIONS_PARTICIPANTS | GENESYS_CONVERSATIONS_PARTICIPANTS_DLY | conversations/*/*.json | 20 |
| 2 | Genesys_Conversations | GENESYS_CONVERSATIONS_DLY | conversations/*/*.json | 8 |
| 3 | GENESYS_QUEUE | - | queues/*.json | 3 |
| 4 | GENESYS_SKILLS | GENESYS_SKILLS_DAILY | skills/*.json | 5 |
| 5 | GENESYS_USERS | GENESYS_USERS_DLY | users/*.json | 7 |
| 6 | GENESYS_QUEUE | GENESYS_QUEUE_DLY | queues/*.json | 3 |
| 7 | GENESYS_SKILLS | GENESYS_SKILLS_DAILY | skills/*.json | 5 |
| 8 | GENESYS_USERS | GENESYS_USERS_DLY | users/*.json | 7 |
| 9 | GENESYS_WRAPUP_CODES | GENESYS_WRAPUP_CODES | wrapupcodes/*.json | 9 |
| 10 | GENESYS_CONVERSATIONS_SESS | GENESYS_CONVERSATIONS_PARTICIPANTS_SESS_DLY | conversations/*/*.json | 13 |
| 11 | GENESYS_CONVERSATIONS_SESS_METRICS | GENESYS_CONVERSATIONS_PARTICIPANTS_SESS_METRICS_DLY | conversations/*/*.json | 6 |
| 12 | GENESYS_CONVERSATIONS_SESS_SEGMENTS | GENESYS_CONVERSATIONS_PARTICIPANTS_SESS_SEGMENTS_DLY | conversations/*/*.json | 11 |
| 13 | GENESYS_USER_PRESENCE | GENESYS_USER_PRESENCE_DLY | user_details/*.json | 5 |
| 14 | GENESYS_USER_ROUTING | GENESYS_USER_ROUTING_DLY | user_details/*.json | 4 |

---

## 🔄 Migration Process

### Step 1: Save JSON Files to Lakehouse
Instead of processing API responses directly in Python, save the JSON responses to your lakehouse:

```python
# Old: Process in Python
conversations_df, participants_df, sessions_df = normalize_conversations_data(response.json())

# New: Save to lakehouse
with open(f'/lakehouse/Files/Genesys/conversations/{queue_id}/{date}.json', 'w') as f:
    json.dump(response.json(), f)
```

**Lakehouse File Structure:**
```
Files/Genesys/
├── conversations/
│   ├── queue1/
│   │   └── 2025-01-15.json
│   └── queue2/
│       └── 2025-01-15.json
├── queues/
│   └── 2025-01-15.json
├── skills/
│   └── 2025-01-15.json
├── users/
│   └── 2025-01-15.json
├── wrapupcodes/
│   └── 2025-01-15.json
└── user_details/
    └── 2025-01-15.json
```

### Step 2: Load Configurations
Run the SQL file `genesys_complete_config_inserts.sql` in a Fabric Lakehouse notebook:

```sql
-- Copy and paste the entire contents of genesys_complete_config_inserts.sql
-- This creates all 14 configurations
```

### Step 3: Run Universal JSON Loader
Execute the Universal_JSON_Loader_V3 notebook with parameter:

```python
# To process all Genesys configs
config_filter = "GENESYS%"

# Or process specific config
config_id = 10  # For sessions data
```

---

## 📋 Detailed Mapping

### 1. GENESYS_QUEUE
**Old Python Code:**
```python
url = "https://api.usw2.pure.cloud/api/v2/routing/queues?pageSize=200"
response = requests.get(url, headers=headers)
queuelist = response.json()['entities']
qdf = pd.DataFrame(queuelist)
qdf = qdf[['id','name','division.name']]
```

**New Config:**
- Source: `Files/Genesys/queues/*.json`
- JSON Paths:
  - `$.entities[*].id` → ID
  - `$.entities[*].name` → NAME
  - `$.entities[*].division.name` → DIVISION_NAME

---

### 2. GENESYS_CONVERSATIONS
**Old Python Code:**
```python
conversations_df = pd.json_normalize(response['conversations'])
conversations_df = conversations_df[['conversationEnd', 'conversationId', ...]]
```

**New Config:**
- Source: `Files/Genesys/conversations/*/*.json`
- JSON Paths:
  - `$.conversations[*].conversationId` → conversationId
  - `$.conversations[*].conversationStart` → conversationStart
  - `$.conversations[*].conversationEnd` → conversationEnd
  - etc.

---

### 3. GENESYS_CONVERSATIONS_PARTICIPANTS
**Old Python Code:**
```python
participants = []
for convo in response['conversations']:
    for participant in convo.get('participants', []):
        participant_copy = participant.copy()
        participant_copy['conversationId'] = convo['conversationId']
        participants.append(participant_copy)
participants_df = pd.json_normalize(participants)
```

**New Config:**
- The Universal Loader handles array explosion automatically
- JSON Paths use `[*]` notation:
  - `$.conversations[*].participants[*].participantId`
  - `$.conversations[*].participants[*].purpose`

---

### 4. GENESYS_CONVERSATIONS_SESS_METRICS (4 levels deep!)
**Old Python Code:**
```python
metrics = []
for participant in participants:
    for session in participant.get('sessions', []):
        for metric in session.get('metrics', []):
            metric_record = metric.copy()
            metric_record['conversationId'] = participant['conversationId']
            metrics.append(metric_record)
```

**New Config:**
- Uses 4-level array explosion: `$.conversations[*].participants[*].sessions[*].metrics[*].name`
- Universal Loader V3 supports unlimited nesting levels!

---

## ⚡ Benefits of New Approach

### Old Python Script
- ❌ 500+ lines of code
- ❌ Hardcoded table names and columns
- ❌ Manual DataFrame manipulation
- ❌ Oracle-specific INSERT logic
- ❌ Requires code changes for new fields
- ❌ No reusability

### New Config-Driven Loader
- ✅ No code needed - just config rows
- ✅ Declarative JSON path mappings
- ✅ Automatic array explosion (unlimited levels)
- ✅ Works with any Lakehouse table
- ✅ Add columns by adding config rows
- ✅ Fully reusable for any JSON source

---

## 🚀 Next Steps

1. **Test with Sample Data**
   - Save a small JSON file to `Files/Genesys/conversations/test/`
   - Run Universal Loader with config_id = 2
   - Verify data in target table

2. **Migrate API Calls**
   - Update your Python script to save JSON files instead of processing
   - Schedule API calls to run before the loader

3. **Schedule Universal Loader**
   - Set up Fabric Pipeline to run Universal_JSON_Loader_V3 notebook
   - Use parameter: `config_filter = "GENESYS%"`
   - Schedule after JSON files are saved

4. **Monitor & Validate**
   - Compare row counts: old tables vs new tables
   - Validate data quality
   - Retire old Python script once confident

---

## 📝 Notes

- **Date Ranges:** Your old script uses `result_strings` for date filtering. In the new approach, organize JSON files by date in folders.
- **History Tables:** The old script had `INSERT INTO ..._HISTORY` logic. You can add this as post-processing or use `load_mode: 'append'` in configs.
- **Transformations:** The old script had REGEXP_REPLACE for activeSkillIds. Add this as `custom_transforms` in config or in a post-processing view.
- **Email Notifications:** Keep your email notification logic in a separate orchestration script.

---

## 🔍 Troubleshooting

**Issue:** Column not appearing in output
- Check JSON path syntax (use `[*]` for arrays)
- Verify field exists in source JSON
- Check data_type compatibility

**Issue:** Array not exploding
- Ensure JSON path includes `[*]`
- V3 notebook supports unlimited nesting

**Issue:** Performance slow
- Check file sizes (split large JSONs)
- Use partition by date in folder structure
- Enable caching in notebook

---

## 📞 Support

For questions or issues:
- Review logs in Universal_JSON_Loader_V3 notebook output
- Check Config.json_loader_configs for enabled status
- Verify JSON files exist at source_path
- Contact EDW Theia App team @groupeisdwprod@cshs.org

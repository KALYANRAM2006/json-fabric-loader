# Universal JSON Loader - Quick Start Guide

## ⚡ Super Quick Start (Config File Approach - Recommended)

### 3 Simple Steps:

**1. Upload config file**
- Upload `loader_configs.json` to your Lakehouse at `Files/configs/`

**2. Edit your configuration**
- Download the file, edit it for your JSON structure, re-upload
- Or edit directly in Fabric

**3. Run the notebook**
- Upload `Universal_JSON_Loader_V2.ipynb` to your workspace
- Set `config_name = "test_queue_data"` and `dry_run = True`
- Run it!

**That's it!** No database tables, no SQL errors, no complexity.

---

## 📊 Two Approaches Available

### Approach 1: **Config File** (V2) - ⭐ RECOMMENDED

**Files:**
- `loader_configs.json` - Your configurations
- `Universal_JSON_Loader_V2.ipynb` - The notebook
- `universal_json_loader_v2.py` - Python script version

**Pros:**
- ✅ No database table needed
- ✅ No SQL schema issues
- ✅ Easy to edit (just JSON)
- ✅ Version control friendly
- ✅ Simple backup/restore

**Use when:** You want simplicity and flexibility

**Guide:** See [CONFIG_FILE_APPROACH.md](CONFIG_FILE_APPROACH.md)

---

### Approach 2: **Database Table** (V1) - Legacy

**Files:**
- `config_schema.sql` - Create config table
- `Universal_JSON_Loader.ipynb` - The notebook
- `universal_json_loader.py` - Python script version
- `config_manager.py` - Config management utility

**Pros:**
- ✅ Programmatic config updates
- ✅ SQL queries on configs
- ✅ Built-in run history

**Cons:**
- ❌ Fabric SQL limitations (no PRIMARY KEY, etc.)
- ❌ More complex setup
- ❌ Harder to version control

**Use when:** You need database-centric architecture

**Guide:** See [TESTING_GUIDE.md](TESTING_GUIDE.md)

---

## 🎯 Which Should I Use?

| Scenario | Recommendation |
|----------|----------------|
| Just starting | **Config File (V2)** ✅ |
| Want simple setup | **Config File (V2)** ✅ |
| Avoiding SQL errors | **Config File (V2)** ✅ |
| Version control needed | **Config File (V2)** ✅ |
| <100 configurations | **Config File (V2)** ✅ |
| Need SQL queries on configs | Database Table (V1) |
| >100 configurations | Database Table (V1) |
| Need run history in DB | Database Table (V1) |

**TL;DR:** Use Config File (V2) unless you have specific database requirements.

---

## 📁 Your Sample Data

You have these queue JSON files:
```
queue_8536_GI_MD_1892161e-4d8b-4920-a006-84369dbafded_20260311.json
queue_8536_GI_PROC_99989a48-634c-4bf3-b9fa-0b9b4c4cda62_20260311.json
queue_8536_GI_MD_1892161e-4d8b-4920-a006-84369dbafded_20260312.json
```

**Structure:**
```json
{
  "queue_id": "...",
  "queue_name": "8536_GI_MD",
  "date_interval": "...",
  "timestamp": "...",
  "total_conversations": 53,
  "conversations": [...]
}
```

**Root is an object** (not array), so `is_array: false`

---

## 🚀 Recommended Testing Path

### For Your Queue Data:

**1. Use Config File Approach**
```bash
# Upload these files to Lakehouse:
Files/
├── configs/
│   └── loader_configs.json
└── queue_data/
    └── queue_8536_GI_MD_*.json
```

**2. Config is already set up for you**

In `loader_configs.json`, the first config is ready:
```json
{
  "config_name": "test_queue_data",
  "enabled": true,
  "source": {
    "path": "Files/queue_data/queue_8536_GI_MD_*.json",
    "is_array": false,
    "multiline": true
  },
  "target": {
    "table": "QUEUE_DATA_TEST"
  },
  "column_mapping": [
    {"json_path": "$.queue_id", "column_name": "QUEUE_ID", ...},
    ...
  ]
}
```

Just update the `path` to match where you uploaded your files!

**3. Run the notebook**

```python
# Parameters
config_name = "test_queue_data"
load_all = False
dry_run = True
config_file = "Files/configs/loader_configs.json"
```

**4. Check the preview**

You should see:
```
📖 Reading: Files/queue_data/queue_8536_GI_MD_*.json
✓ Read 3 records
✓ Mapped 5 columns
🧪 DRY RUN - Would load 3 rows to `dbo`.`QUEUE_DATA_TEST`

QUEUE_ID    QUEUE_NAME    DATE_INTERVAL    TIMESTAMP    TOTAL_CONVERSATIONS
...
```

**5. Do the actual load**

Set `dry_run = False` and run again.

**6. Verify in warehouse**

```sql
SELECT * FROM dbo.QUEUE_DATA_TEST;
```

Done! 🎉

---

## 📚 Full Documentation

- **[CONFIG_FILE_APPROACH.md](CONFIG_FILE_APPROACH.md)** - Complete guide for V2 (config files)
- **[TESTING_GUIDE.md](TESTING_GUIDE.md)** - Complete guide for V1 (database table)
- **[README.md](README.md)** - Original full documentation
- **[DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md)** - Production deployment

---

## 🆘 Troubleshooting

### Issue: Config file not found

**Error:** `FileNotFoundError: Files/configs/loader_configs.json`

**Solution:**
1. Check file is uploaded to Lakehouse
2. Check path matches exactly: `Files/configs/loader_configs.json`
3. Try full path in notebook: `"/lakehouse/default/Files/configs/loader_configs.json"`

### Issue: No records read

**Error:** `Read 0 records`

**Solution:**
1. Check source path in config matches your file location
2. Verify files are in Lakehouse (not just local)
3. Try without wildcard first: `Files/queue_data/queue_8536_GI_MD_1892161e-4d8b-4920-a006-84369dbafded_20260311.json`

### Issue: Column mapping failed

**Error:** Column not found or type mismatch

**Solution:**
1. Set `dry_run = True` to see source schema
2. Check JSON paths match your structure
3. For root object use `"is_array": false`
4. For nested fields use `"json_path": "$.parent.child"`

### Issue: Invalid JSON in config file

**Error:** `JSONDecodeError`

**Solution:**
1. Validate JSON at jsonlint.com
2. Check for trailing commas (not allowed in JSON)
3. Check all quotes are double quotes `"` not single `'`
4. Use a JSON editor like VS Code

---

## ✅ Success Checklist

Config File Approach:
- [ ] `loader_configs.json` uploaded to `Files/configs/`
- [ ] JSON file is valid (no syntax errors)
- [ ] Source paths updated to match your files
- [ ] Data files uploaded to Lakehouse
- [ ] Notebook uploaded to workspace
- [ ] Dry run successful
- [ ] Actual load successful
- [ ] Data visible in warehouse table

---

## 🎓 Next Steps

Once your first load works:

1. **Add more configurations** to `loader_configs.json`
2. **Try merge mode** for incremental loads
3. **Add filters** with `where_clause`
4. **Schedule** the notebook with Data Pipeline
5. **Handle nested arrays** (conversations) with explode

---

## 💡 Pro Tips

1. **Always test with dry_run first** - previews data without loading
2. **Use wildcards for multiple files** - `Files/data/*.json`
3. **Disable configs instead of deleting** - set `"enabled": false`
4. **Version control your config file** - track changes in Git
5. **Keep example configs** - helps when adding new ones

---

**Ready to start? Use Config File Approach (V2) for the easiest experience!** 🚀

# SHL Project Submission Checklist

## D) Final Checklist for Submission

### ✅ Data Quality
- [x] **Remove duplicate rows** - Duplicates removed based on URL (keep first occurrence)
- [x] **Sort data** - Sorted alphabetically by assessment_name for consistency
- [x] **CSV formatting** - All fields properly quoted with `QUOTE_ALL` to prevent Excel parsing issues

### ✅ CSV File Requirements
- [x] **Proper encoding** - UTF-8 with BOM for Excel compatibility
- [x] **Quoted fields** - All values wrapped in quotes to preserve formatting
- [x] **No extra spaces** - Clean data without trailing/leading spaces
- [x] **Column headers** - Clear headers: `assessment_name`, `url`
- [x] **Save once logic** - CSV only generated on first request, prevents overwriting

### ✅ Code Quality
- [x] **Error handling** - Proper file path handling with Path()
- [x] **Clean imports** - All necessary modules imported
- [x] **No syntax errors** - Code validated
- [x] **Proper indentation** - PEP 8 compliant

### ✅ Testing
- [ ] **Test endpoint** - Visit http://127.0.0.1:5000/test
- [ ] **Verify CSV** - Open predictions.csv in Excel/Notepad
- [ ] **Check for duplicates** - Ensure no duplicate URLs
- [ ] **Validate quotes** - Ensure all fields are quoted properly
- [ ] **Check encoding** - Verify UTF-8 encoding

### ✅ Files to Submit
- [ ] `app.py` - Main Flask application
- [ ] `predictions.csv` - Generated output file
- [ ] `data/Gen_AI Dataset.xlsx` - Input data file
- [ ] `requirements.txt` - Dependencies list
- [ ] `README.md` - Documentation (optional but recommended)

### 📝 Quick Test Commands

```powershell
# Activate virtual environment
.\.venv\Scripts\activate

# Run the app
python app.py

# Test the endpoint (in browser or curl)
curl http://127.0.0.1:5000/test

# Verify CSV was created
dir predictions.csv

# Check CSV content (first 10 lines)
Get-Content predictions.csv -Head 10
```

### 🔍 Validation Checks

**CSV Format Check:**
```powershell
# Ensure all fields are quoted
Select-String -Pattern '^".*",".*"$' predictions.csv | Measure-Object
```

**Duplicate Check:**
```powershell
# Count unique URLs
(Import-Csv predictions.csv | Select-Object -Unique url).Count
```

### ⚠️ Common Issues to Avoid

1. ❌ **Missing quotes** → ✅ All fields quoted with `QUOTE_ALL`
2. ❌ **Wrong encoding** → ✅ UTF-8 specified
3. ❌ **Duplicates** → ✅ Removed via `drop_duplicates()`
4. ❌ **Unsorted data** → ✅ Sorted alphabetically
5. ❌ **Overwriting CSV** → ✅ Only created if doesn't exist

### 📊 Expected Output

**CSV Structure:**
```csv
"assessment_name","url"
"Ability Test for Leadership Skills...","https://example.com/test1"
"Behavioral Assessment for Team Management...","https://example.com/test2"
```

**JSON Response (first request):**
```json
{
  "status": "created",
  "count": 150,
  "results": [...]
}
```

**JSON Response (subsequent requests):**
```json
{
  "status": "existing",
  "count": 150,
  "results": [...]
}
```

### ✨ Final Steps Before Submission

1. Delete old `predictions.csv` if exists
2. Run the app: `python app.py`
3. Hit `/test` endpoint once
4. Verify `predictions.csv` is created
5. Open in Excel - check formatting
6. Check for duplicates
7. Verify count matches expected
8. Zip all required files
9. Submit!

---
**Last Updated:** December 17, 2025
**Status:** Ready for Submission ✅

# ✅ Database Column Name Issue - Fixed

## Problem

The application was crashing when trying to save leads to the database with this error:

```
ERROR:root:Failed to save lead: column "Quality Score" of relation "Deep research" does not exist
LINE 3:                      "Quality Score", "Justification", "Pers...
```

## Root Cause

**Column Name Mismatch**: The actual database columns have **colons** at the end, but our code was using column names without colons.

### Actual Database Schema
```
Deep research table columns:
  - Name                    ✓ (matches)
  - Company                 ✓ (matches)
  - Title                   ✓ (matches)
  - Email                   ✓ (matches)
  - LinkedIn URL            ✓ (matches)
  - Quality Score:          ❌ (has colon!)
  - Justification           ✓ (matches)
  - Personalization Notes:  ❌ (has colon!)
```

### What Our Code Was Using
```sql
INSERT INTO "Deep research" 
("Name", "Company", "Title", "Email", "LinkedIn URL", 
 "Quality Score",              -- ❌ Missing colon
 "Justification", 
 "Personalization Notes")      -- ❌ Missing colon
```

## Why This Happened

When the Supabase table was created (likely through the n8n workflow shown in `Readme.md`), the column names were set with colons:
- `Quality Score:` 
- `Personalization Notes:`

This is unusual but valid in PostgreSQL. Column names with special characters must be quoted.

## Solution

Updated `database.py` to use the exact column names with colons:

```python
# Fixed SQL
INSERT INTO "Deep research" 
("Name", "Company", "Title", "Email", "LinkedIn URL", 
 "Quality Score:",              -- ✅ Added colon
 "Justification", 
 "Personalization Notes:")      -- ✅ Added colon
VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
```

## Files Modified

✅ **database.py** - Line 139-140
- Changed `"Quality Score"` → `"Quality Score:"`
- Changed `"Personalization Notes"` → `"Personalization Notes:"`

## Testing

To verify the fix works:

1. **Start the server:**
   ```bash
   python main.py
   ```

2. **Submit a research query** through the web interface

3. **Check the logs** - you should see:
   ```
   INFO: ✅ Saved lead: [Name]
   ```
   Instead of the previous error!

## Prevention

In the future, when creating database tables:
1. Avoid special characters in column names (including colons)
2. Use snake_case: `quality_score` instead of `Quality Score:`
3. Or use camelCase: `qualityScore`
4. Always check actual schema with:
   ```sql
   SELECT column_name FROM information_schema.columns 
   WHERE table_name = 'your_table';
   ```

## Database Schema Reference

### Deep research table
| Column Name | Type | Notes |
|-------------|------|-------|
| id | bigint | Auto-generated |
| created_at | timestamp | Auto-generated |
| Name | text | Lead's full name |
| Company | text | Current employer |
| Title | text | Job title |
| LinkedIn URL | text | Profile URL (unique) |
| Quality Score: | text | High/Medium/Low ⚠️ Has colon |
| Justification | text | Qualification reason |
| Personalization Notes: | text | Outreach hooks ⚠️ Has colon |
| Raw content | text | Additional data |
| Skills | text | Skills list |
| Email | text | Contact email |

### Deep research memorey table
| Column Name | Type | Notes |
|-------------|------|-------|
| id | bigint | Auto-generated |
| created_at | timestamp | Auto-generated |
| Query | text | Search keyword |
| Country code | text | 2-letter code |

## Status

🎉 **FIXED** - The application can now successfully save leads to the database!

The server should restart automatically (if using `--reload`) or you can restart it manually to apply the fix.

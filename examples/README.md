# AutoFlow Examples

This directory contains example automations you can import into AutoFlow.

## How to Use

1. **In AutoFlow**, press `I` to open Import/Export
2. Copy the contents of any `.json` file below
3. Paste into the text area
4. Click "Import"
5. Customize as needed

## Available Examples

### 1. Daily Backup (`daily-backup.json`)
**What it does:**
- Runs daily at 2 AM
- Creates date-stamped tar.gz backup
- Sends notification when complete
- Retries up to 2 times on failure

**Customize:**
- Change time: Modify `cron` value
- Change backup path: Edit `command` to your important files
- Change backup destination: Edit tar output path

---

### 2. Download Organizer (`download-organizer.json`)
**What it does:**
- Watches Downloads folder for new files
- Creates folders by file extension
- Moves files to appropriate folder
- Sends notification for each file

**Customize:**
- Change watch path: Edit `path` to your Downloads folder
- Add file type filters: Modify `pattern` (e.g., `*.pdf` for PDFs only)

---

### 3. Service Health Monitor (`service-monitor.json`)
**What it does:**
- Checks service health every 5 minutes
- Sends results to Discord webhook
- Only alerts on successful checks
- Retries 3 times on failure

**Customize:**
- Change check frequency: Modify `cron` (e.g., `*/10 * * * *` for 10 minutes)
- Change service URL: Edit `url` to your API endpoint
- Add Discord webhook: Replace `YOUR_WEBHOOK_ID` and `YOUR_WEBHOOK_TOKEN`
- Switch to Slack: Change `platform` to `"slack"` and update URL

---

## Tips

### Getting Discord Webhook URL
1. Discord Server → Server Settings → Integrations
2. Webhooks → New Webhook
3. Copy the webhook URL
4. Paste in the automation config

### Getting Slack Webhook URL
1. Go to https://api.slack.com/messaging/webhooks
2. Create Incoming Webhook
3. Copy the webhook URL
4. Paste in the automation config

### Modifying Cron Schedules
```
*/5 * * * *   - Every 5 minutes
0 * * * *     - Every hour
0 0 * * *     - Daily at midnight
0 2 * * *     - Daily at 2 AM
0 9 * * 1-5   - 9 AM on weekdays
```

### Common File Patterns
```
*           - All files
*.pdf       - PDF files only
*.jpg       - JPG images only
Screenshot* - Files starting with "Screenshot"
```

## Creating Your Own Examples

Export your automations:
1. Press `I` in AutoFlow
2. Click "Export (Copy)"
3. Save to a `.json` file
4. Share with others!

## Need More Examples?

Check the main README.md for more complex use cases:
- Email alerts
- Multi-step workflows
- Conditional execution
- Variable usage

---

**Contribute your examples!** Share your cool automations via pull requests.

# AutoFlow v2.0 - Advanced Personal Automation Engine

A powerful, production-ready automation tool with a beautiful interactive TUI. Build complex workflows, chain actions, and automate everything from a single self-contained Python file.

![Version](https://img.shields.io/badge/version-2.0-blue.svg)
![Python](https://img.shields.io/badge/python-3.8+-green.svg)
![License](https://img.shields.io/badge/license-MIT-blue.svg)

## What's New in v2.0

AutoFlow v2.0 is a complete rewrite with 10x more features and power:

### Core Improvements
- **Variable Substitution Engine** - Use ${date}, ${time}, ${user}, ${file_path} and more
- **Action Chaining** - Run multiple actions in sequence with context passing
- **Conditional Logic** - Execute actions based on conditions (if/then/else)
- **Retry Logic** - Auto-retry failed automations with configurable delays
- **Statistics Dashboard** - Track success rates, execution times, performance

### New Triggers
- **HTTP Webhook Server** - Trigger automations via HTTP requests
- **Enhanced File Watching** - More event types, better pattern matching
- **Cron Scheduling** - Still the best time-based trigger

### New Actions
- **Email** - Send emails via SMTP (Gmail, etc.)
- **Discord/Slack Webhooks** - Post to Discord channels or Slack
- **Clipboard Operations** - Copy/paste automation
- **Enhanced HTTP** - Better REST API support
- **Shell Commands** - With timeout and error handling
- **File Operations** - Copy, move, delete with variable paths

### UX Enhancements
- **Templates System** - 5 built-in templates, instant automation creation
- **Import/Export** - Share automations as JSON
- **Help System** - Built-in variable reference and documentation
- **Better UI** - More screens, better navigation, richer information
- **Statistics Header** - Real-time overview of all automations

## Features Overview

### Triggers
| Trigger | Description | Example |
|---------|-------------|---------|
| **Schedule (Cron)** | Time-based automation | Every 5 minutes, daily at 2 AM |
| **File Watch** | Monitor file system events | New downloads, file modifications |
| **HTTP Webhook** | Trigger via HTTP request | External systems, webhooks, APIs |

### Actions
| Action | Description | Use Case |
|--------|-------------|----------|
| **Shell** | Execute commands | Backups, scripts, maintenance |
| **Notification** | Desktop alerts | Monitoring, reminders |
| **HTTP** | REST API calls | Health checks, integrations |
| **File** | Copy/move/delete | Organization, cleanup |
| **Email** | Send emails | Reports, alerts |
| **Webhook** | Discord/Slack | Team notifications |
| **Clipboard** | Copy/paste | Data transfer |

### Variables
Use variables anywhere in your automation configs:

**Date/Time:**
- `${date}` - 2025-12-25
- `${time}` - 23:30:45
- `${datetime}` - 2025-12-25 23:30:45
- `${timestamp}` - 1735171845
- `${year}`, `${month}`, `${day}`, `${hour}`, `${minute}`, `${second}`

**System:**
- `${user}` - Current username
- `${home}` - Home directory path
- `${hostname}` - System hostname
- `${cwd}` - Current working directory

**File Triggers:**
- `${file_path}` - Full path of triggered file
- `${file_name}` - File name only
- `${file_ext}` - File extension

**Action Chaining:**
- `${last_output}` - Output from previous action
- `${action0_output}` - Output from specific action (by index)

## Installation

### Prerequisites
```bash
# Python 3.8 or higher
python3 --version
```

### Install Dependencies
```bash
pip install textual watchdog apscheduler requests pyperclip
```

On Kali Linux or externally-managed systems:
```bash
pip install --break-system-packages textual watchdog apscheduler requests pyperclip
```

### Download & Run
```bash
# Make executable
chmod +x autoflow.py

# Run
python3 autoflow.py
# or
./autoflow.py
```

## Quick Start

### 1. Launch AutoFlow
```bash
python3 autoflow.py
```

### 2. Try a Template
Press `T` to open templates, select one to create instantly.

### 3. Create Custom Automation
Press `C` to create from scratch:

**Example: Daily Backup**
```json
Name: Daily Backup
Description: Backup important files

Trigger Type: schedule
Trigger Config:
{
  "cron": "0 2 * * *"
}

Actions:
[
  {
    "type": "shell",
    "config": {
      "command": "tar -czf /backup/backup-${date}.tar.gz /important"
    }
  },
  {
    "type": "notification",
    "config": {
      "title": "Backup Complete",
      "message": "Backup created at ${time}"
    }
  }
]
```

## Usage Examples

### Example 1: Download Organizer with Action Chaining
Automatically organize downloads by file type:

```json
Trigger: File Watch
{
  "path": "/home/user/Downloads",
  "event_type": "created",
  "pattern": "*"
}

Actions (chain):
[
  {
    "type": "shell",
    "config": {
      "command": "mkdir -p ~/Downloads/sorted/${file_ext}"
    }
  },
  {
    "type": "file",
    "config": {
      "operation": "move",
      "source": "${file_path}",
      "destination": "~/Downloads/sorted/${file_ext}/${file_name}"
    }
  },
  {
    "type": "notification",
    "config": {
      "title": "File Organized",
      "message": "Moved ${file_name} to ${file_ext} folder"
    }
  }
]
```

### Example 2: Service Health Monitor
Check service health and alert on failure:

```json
Trigger: Schedule
{
  "cron": "*/5 * * * *"
}

Actions (with retry):
[
  {
    "type": "http",
    "config": {
      "url": "https://api.myservice.com/health",
      "method": "GET"
    }
  },
  {
    "type": "webhook",
    "config": {
      "url": "https://discord.com/api/webhooks/YOUR_WEBHOOK",
      "platform": "discord",
      "message": "Health check at ${time}: ${last_output}"
    }
  }
]

Retry Config:
{
  "max_retries": 3,
  "delay": 10
}
```

### Example 3: Webhook-Triggered Deployment
Receive webhook to trigger deployment:

```json
Trigger: HTTP Webhook
{
  "port": 8888,
  "path": "/deploy"
}

Actions:
[
  {
    "type": "shell",
    "config": {
      "command": "cd /app && git pull && docker-compose up -d --build"
    }
  },
  {
    "type": "email",
    "config": {
      "smtp_server": "smtp.gmail.com",
      "username": "your@email.com",
      "password": "app_password",
      "to": "admin@company.com",
      "subject": "Deployment Complete",
      "body": "Deployed at ${datetime}\n\nOutput:\n${last_output}"
    }
  }
]
```

### Example 4: Disk Space Alert
Monitor disk usage and send alert when high:

```json
Trigger: Schedule
{
  "cron": "0 * * * *"
}

Actions:
[
  {
    "type": "shell",
    "config": {
      "command": "df -h / | tail -1 | awk '{print $5}' | cut -d% -f1"
    }
  },
  {
    "type": "notification",
    "config": {
      "title": "Disk Space Alert",
      "message": "Disk usage: ${last_output}%"
    }
  }
]

Conditions:
{
  "type": "output_contains",
  "pattern": "9"
}
```

### Example 5: Screenshot to Cloud
Auto-upload screenshots to cloud storage:

```json
Trigger: File Watch
{
  "path": "/home/user/Pictures",
  "event_type": "created",
  "pattern": "Screenshot"
}

Actions:
[
  {
    "type": "shell",
    "config": {
      "command": "curl -F 'file=@${file_path}' https://file.io"
    }
  },
  {
    "type": "clipboard",
    "config": {
      "operation": "copy",
      "text": "${last_output}"
    }
  },
  {
    "type": "notification",
    "config": {
      "title": "Screenshot Uploaded",
      "message": "Link copied to clipboard"
    }
  }
]
```

## Advanced Features

### Action Chaining
Run multiple actions in sequence, pass data between them:

```json
[
  {
    "type": "shell",
    "config": {"command": "curl https://api.ipify.org"}
  },
  {
    "type": "notification",
    "config": {
      "title": "Your IP",
      "message": "Current IP: ${action0_output}"
    }
  }
]
```

### Conditional Execution
Execute actions based on conditions:

```json
Conditions:
{
  "type": "output_contains",
  "pattern": "success"
}
```

Condition types:
- `always` - Always run (default)
- `on_success` - Only if previous action succeeded
- `on_failure` - Only if previous action failed
- `output_contains` - If output contains pattern
- `output_matches` - If output matches regex

### Retry Logic
Auto-retry failed automations:

```json
Retry Config:
{
  "max_retries": 3,
  "delay": 5
}
```

### Continue on Error
Keep executing actions even if one fails:

```json
{
  "type": "shell",
  "config": {"command": "might_fail.sh"},
  "continue_on_error": true
}
```

## Keyboard Shortcuts

| Key | Action | Description |
|-----|--------|-------------|
| `C` | Create | Create new automation |
| `T` | Templates | Browse automation templates |
| `S` | Statistics | View performance statistics |
| `I` | Import/Export | Import/export automations as JSON |
| `L` | Logs | View execution logs |
| `H` | Help | View help and variable reference |
| `R` | Refresh | Reload all automations |
| `Q` | Quit | Exit AutoFlow |

## UI Screens

### Main Screen
- List of all automations
- Status (enabled/disabled)
- Quick actions (toggle, test, delete)
- Statistics header

### Templates Screen
- Pre-built automation templates
- One-click creation
- Customizable examples

### Statistics Dashboard
- Success/failure rates
- Average execution times
- Total runs per automation
- Last run timestamps

### Import/Export
- Export all automations to JSON
- Import automations from JSON
- Copy to clipboard
- Share with team

### Logs Viewer
- Execution history
- Output and errors
- Duration tracking
- Filter by automation

### Help Screen
- Variable reference
- Keyboard shortcuts
- Quick tips

## Cron Syntax Quick Reference

Format: `minute hour day month day_of_week`

**Common Examples:**
```
*/5 * * * *     - Every 5 minutes
0 * * * *       - Every hour
0 0 * * *       - Daily at midnight
0 2 * * *       - Daily at 2 AM
0 9 * * 1-5     - 9 AM on weekdays
30 14 * * 0     - 2:30 PM every Sunday
0 0 1 * *       - First day of month
0 0 1 1 *       - New Year's Day
*/15 9-17 * * * - Every 15 min, 9 AM - 5 PM
```

**Field Values:**
- Minute: `0-59`
- Hour: `0-23`
- Day: `1-31`
- Month: `1-12`
- Day of week: `0-6` (0 = Sunday)

**Special Characters:**
- `*` - Any value
- `*/n` - Every n units
- `n-m` - Range from n to m
- `n,m,o` - Specific values
- `n/m` - Every m starting at n

## Built-in Templates

### 1. Daily Backup
Backs up important files daily at 2 AM with date-stamped archives.

### 2. Download Organizer
Auto-sorts downloads into folders by file type when created.

### 3. Service Health Check
Monitors service health every hour with HTTP requests.

### 4. Disk Space Alert
Checks disk usage every 30 minutes and alerts when high.

### 5. Webhook Handler
Receives HTTP webhooks and sends desktop notifications.

## Configuration

### Database Location
```
~/.autoflow/autoflow.db
```

### Backup Database
```bash
cp ~/.autoflow/autoflow.db ~/autoflow-backup.db
```

### Reset Everything
```bash
rm -rf ~/.autoflow/
```

### Export Before Reset
Press `I` in AutoFlow, then `Export (Copy)` to save your automations.

## Email Configuration

### Gmail Setup
1. Enable 2FA in your Google account
2. Create an App Password: https://myaccount.google.com/apppasswords
3. Use in automation:

```json
{
  "type": "email",
  "config": {
    "smtp_server": "smtp.gmail.com",
    "smtp_port": 587,
    "username": "your@gmail.com",
    "password": "your_app_password",
    "to": "recipient@email.com",
    "subject": "Alert from AutoFlow",
    "body": "Something happened at ${time}"
  }
}
```

## Discord/Slack Webhooks

### Discord
1. Server Settings → Integrations → Webhooks → New Webhook
2. Copy webhook URL
3. Use in automation:

```json
{
  "type": "webhook",
  "config": {
    "url": "https://discord.com/api/webhooks/...",
    "platform": "discord",
    "message": "Automation triggered at ${time}"
  }
}
```

### Slack
1. Create Incoming Webhook: https://api.slack.com/messaging/webhooks
2. Use in automation:

```json
{
  "type": "webhook",
  "config": {
    "url": "https://hooks.slack.com/services/...",
    "platform": "slack",
    "message": "Alert: ${last_output}"
  }
}
```

## Tips & Best Practices

### 1. Start with Templates
Use templates as a starting point, then customize.

### 2. Test Before Enabling
Always click "Test" before enabling an automation.

### 3. Use Variables
Leverage variables for dynamic, reusable automations.

### 4. Check Logs Regularly
Press `L` to monitor execution history and catch issues.

### 5. Chain Actions Wisely
Keep chains focused. Complex logic might be better in a script.

### 6. Monitor Statistics
Press `S` to track performance and success rates.

### 7. Export Regularly
Press `I` to backup your automations as JSON.

### 8. Set Realistic Cron Times
Don't over-automate. Every 5 minutes is fine, every 10 seconds might be excessive.

### 9. Use Notifications
Add notification actions to stay informed about automation status.

### 10. Secure Credentials
Don't hardcode passwords. Use environment variables or credential managers.

## Troubleshooting

### Automation Not Running
1. Check if enabled (green background)
2. Verify cron syntax (use online validator)
3. Check logs (`L` key) for errors
4. Test manually (Test button)

### File Watch Not Working
1. Verify path exists
2. Check permissions
3. Test with simple pattern (`*`)
4. Ensure event type is correct

### Webhook Not Receiving
1. Check port not in use: `sudo netstat -tulpn | grep 8888`
2. Verify path matches
3. Test with: `curl http://localhost:8888/trigger`
4. Check firewall rules

### Notifications Not Showing
Install notify-send:
```bash
sudo apt install libnotify-bin
```

### Email Failing
1. Verify SMTP server and port
2. Check credentials (use App Password for Gmail)
3. Enable "Less secure app access" or use OAuth
4. Check spam folder

### Import Failing
1. Verify JSON is valid
2. Check format matches export format
3. Ensure all required fields present

## Performance

AutoFlow is lightweight and efficient:
- **Memory**: ~50MB
- **CPU**: Minimal (event-driven)
- **Disk**: <1MB (database grows with logs)
- **Startup**: <1 second

## Security Considerations

1. **Credentials**: Don't store passwords in plain text
2. **Webhook Ports**: Use firewall rules to restrict access
3. **Shell Commands**: Sanitize inputs, avoid user-supplied commands
4. **File Permissions**: Protect automation database
5. **Export Files**: Contains all automation configs, keep secure

## Use Cases

### Development
- Auto-deploy on git push
- Run tests on file changes
- Clear caches periodically
- Monitor build servers

### System Administration
- Scheduled backups
- Disk space monitoring
- Service health checks
- Log rotation
- Certificate renewal reminders

### Personal Productivity
- Organize downloads
- Backup photos
- Daily standup reminders
- Pomodoro timer notifications
- Auto-cleanup temp files

### Monitoring & Alerts
- Website uptime checks
- API health monitoring
- Database backup verification
- Security scan triggers
- Performance metric collection

### Integration & Webhooks
- GitHub webhook handlers
- CI/CD pipeline triggers
- Slack/Discord notifications
- Email report automation
- Data synchronization

## Architecture

AutoFlow is built as a single, self-contained Python file:

**Components:**
- `VariableSubstitutor` - Dynamic variable replacement
- `AutoFlowDB` - SQLite database management
- `ActionExecutor` - Action execution and chaining
- `AutomationEngine` - Core scheduling and trigger engine
- `WebhookTrigger` - HTTP webhook server
- `FileSystemWatcher` - File monitoring
- `AutoFlowApp` - Textual TUI application

**Design Principles:**
- Single file for easy distribution
- SQLite for persistence
- Background scheduler for cron
- Event-driven architecture
- Modular action system
- Extensible design

## Future Enhancements

Potential features for v3.0:
- API server for remote control
- Web-based dashboard
- Plugin system
- More condition types
- YAML configuration support
- Multi-user support
- Cloud sync
- Mobile app integration

## Contributing

This is a single-file tool designed for simplicity and portability. Feel free to:
- Fork and modify
- Add new action types
- Create templates
- Share improvements
- Report issues

## License

MIT License - Free to use, modify, and distribute.

## Credits

Built with:
- [Textual](https://textual.textualize.io/) - Amazing TUI framework
- [APScheduler](https://apscheduler.readthedocs.io/) - Advanced scheduler
- [Watchdog](https://python-watchdog.readthedocs.io/) - File system monitoring
- [Requests](https://requests.readthedocs.io/) - HTTP library

## Support

- **Issues**: Report bugs and feature requests
- **Discussions**: Share templates and use cases
- **Documentation**: This README and built-in help (`H` key)

---

**AutoFlow v2.0** - Automate everything, beautifully.

Built with Python, powered by automation, designed for productivity.

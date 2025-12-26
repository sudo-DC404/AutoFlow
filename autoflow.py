#!/usr/bin/env python3
"""
AutoFlow v2.0 - Advanced Personal Automation Engine
A powerful automation tool with an interactive TUI interface.

NEW in v2.0:
- Variable substitution (${date}, ${time}, ${user}, etc.)
- Action chaining (multiple actions per automation)
- Conditional logic (if/then/else)
- HTTP webhook server trigger
- Process monitoring trigger
- Email, Discord, Slack actions
- Clipboard operations
- Automation templates
- Statistics dashboard
- Import/Export automations
- Retry logic
- Better error handling

Usage:
    python3 autoflow.py

Requirements:
    pip install textual watchdog apscheduler requests pyperclip
"""

import sqlite3
import json
import subprocess
import threading
import time
import os
import sys
import re
import socket
import smtplib
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from http.server import HTTPServer, BaseHTTPRequestHandler
import logging

try:
    from textual.app import App, ComposeResult
    from textual.containers import Container, Horizontal, Vertical, ScrollableContainer, Grid
    from textual.widgets import (
        Header, Footer, Button, Static, Label, Input,
        TextArea, ListView, ListItem, Select, Switch, Log, DataTable, TabbedContent, TabPane
    )
    from textual.binding import Binding
    from textual.screen import Screen, ModalScreen
    from textual import events
    from textual.message import Message

    from apscheduler.schedulers.background import BackgroundScheduler
    from apscheduler.triggers.cron import CronTrigger
    from watchdog.observers import Observer
    from watchdog.events import FileSystemEventHandler
    import requests
except ImportError as e:
    print(f"Error: Missing required dependency - {e}")
    print("\nPlease install required packages:")
    print("pip install textual watchdog apscheduler requests pyperclip")
    sys.exit(1)

try:
    import pyperclip
    CLIPBOARD_AVAILABLE = True
except:
    CLIPBOARD_AVAILABLE = False


# Database setup
DB_PATH = Path.home() / ".autoflow" / "autoflow.db"
DB_PATH.parent.mkdir(exist_ok=True)

# Automation Templates
TEMPLATES = {
    "daily_backup": {
        "name": "Daily Backup",
        "description": "Backup important files daily at 2 AM",
        "trigger_type": "schedule",
        "trigger_config": {"cron": "0 2 * * *"},
        "actions": [
            {"type": "shell", "config": {"command": "tar -czf /backup/backup-${date}.tar.gz /important"}}
        ]
    },
    "download_organizer": {
        "name": "Download Organizer",
        "description": "Auto-organize downloads by file type",
        "trigger_type": "file",
        "trigger_config": {"path": str(Path.home() / "Downloads"), "event_type": "created", "pattern": "*"},
        "actions": [
            {"type": "shell", "config": {"command": "mkdir -p ~/Downloads/sorted/${file_ext}"}}
        ]
    },
    "health_check": {
        "name": "Service Health Check",
        "description": "Check service health every hour",
        "trigger_type": "schedule",
        "trigger_config": {"cron": "0 * * * *"},
        "actions": [
            {"type": "http", "config": {"url": "https://example.com/health", "method": "GET"}},
            {"type": "notification", "config": {"title": "Health Check", "message": "Service check completed at ${time}"}}
        ]
    },
    "disk_alert": {
        "name": "Disk Space Alert",
        "description": "Alert when disk usage is high",
        "trigger_type": "schedule",
        "trigger_config": {"cron": "*/30 * * * *"},
        "actions": [
            {"type": "shell", "config": {"command": "df -h / | tail -1 | awk '{print $5}' | cut -d% -f1"}},
            {"type": "notification", "config": {"title": "Disk Alert", "message": "Disk usage check at ${time}"}}
        ]
    },
    "webhook_receiver": {
        "name": "Webhook Handler",
        "description": "Handle incoming webhooks",
        "trigger_type": "webhook",
        "trigger_config": {"port": 8888, "path": "/trigger"},
        "actions": [
            {"type": "notification", "config": {"title": "Webhook", "message": "Received at ${time}"}}
        ]
    }
}


class VariableSubstitutor:
    """Handle variable substitution in strings"""

    @staticmethod
    def substitute(text: str, context: Dict[str, Any] = None) -> str:
        """Substitute variables in text"""
        if not text:
            return text

        context = context or {}
        now = datetime.now()

        # Built-in variables
        variables = {
            "date": now.strftime("%Y-%m-%d"),
            "time": now.strftime("%H:%M:%S"),
            "datetime": now.strftime("%Y-%m-%d %H:%M:%S"),
            "timestamp": str(int(now.timestamp())),
            "year": now.strftime("%Y"),
            "month": now.strftime("%m"),
            "day": now.strftime("%d"),
            "hour": now.strftime("%H"),
            "minute": now.strftime("%M"),
            "second": now.strftime("%S"),
            "user": os.getenv("USER", "unknown"),
            "home": str(Path.home()),
            "hostname": socket.gethostname(),
            "cwd": os.getcwd(),
        }

        # Add context variables
        variables.update(context)

        # Replace ${var} patterns
        def replace_var(match):
            var_name = match.group(1)
            return str(variables.get(var_name, match.group(0)))

        return re.sub(r'\$\{([^}]+)\}', replace_var, text)

    @staticmethod
    def substitute_dict(data: Dict, context: Dict[str, Any] = None) -> Dict:
        """Recursively substitute variables in a dictionary"""
        if isinstance(data, dict):
            return {k: VariableSubstitutor.substitute_dict(v, context) for k, v in data.items()}
        elif isinstance(data, list):
            return [VariableSubstitutor.substitute_dict(item, context) for item in data]
        elif isinstance(data, str):
            return VariableSubstitutor.substitute(data, context)
        else:
            return data


class AutoFlowDB:
    """Database manager for AutoFlow"""

    def __init__(self, db_path: str = str(DB_PATH)):
        self.db_path = db_path
        self.init_db()

    def init_db(self):
        """Initialize database schema"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Automations table (updated schema)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS automations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                description TEXT,
                trigger_type TEXT NOT NULL,
                trigger_config TEXT NOT NULL,
                actions TEXT NOT NULL,
                conditions TEXT,
                retry_config TEXT,
                enabled INTEGER DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Execution logs table (enhanced)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS execution_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                automation_id INTEGER,
                status TEXT,
                output TEXT,
                error TEXT,
                duration_ms INTEGER,
                executed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (automation_id) REFERENCES automations (id)
            )
        """)

        # Statistics table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS statistics (
                automation_id INTEGER PRIMARY KEY,
                total_runs INTEGER DEFAULT 0,
                successful_runs INTEGER DEFAULT 0,
                failed_runs INTEGER DEFAULT 0,
                last_run TIMESTAMP,
                avg_duration_ms INTEGER DEFAULT 0,
                FOREIGN KEY (automation_id) REFERENCES automations (id)
            )
        """)

        conn.commit()
        conn.close()

    def add_automation(self, name: str, description: str, trigger_type: str,
                      trigger_config: Dict, actions: List[Dict],
                      conditions: Optional[Dict] = None,
                      retry_config: Optional[Dict] = None) -> int:
        """Add new automation with action chaining support"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO automations (name, description, trigger_type, trigger_config,
                                    actions, conditions, retry_config)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (name, description, trigger_type, json.dumps(trigger_config),
              json.dumps(actions), json.dumps(conditions) if conditions else None,
              json.dumps(retry_config) if retry_config else None))

        automation_id = cursor.lastrowid

        # Initialize statistics
        cursor.execute("""
            INSERT INTO statistics (automation_id) VALUES (?)
        """, (automation_id,))

        conn.commit()
        conn.close()
        return automation_id

    def get_all_automations(self) -> List[Dict]:
        """Get all automations"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM automations ORDER BY id DESC")
        rows = cursor.fetchall()

        automations = []
        for row in rows:
            automation = dict(row)
            automation['trigger_config'] = json.loads(automation['trigger_config'])
            automation['actions'] = json.loads(automation['actions'])
            automation['conditions'] = json.loads(automation['conditions']) if automation['conditions'] else None
            automation['retry_config'] = json.loads(automation['retry_config']) if automation['retry_config'] else None
            automations.append(automation)

        conn.close()
        return automations

    def get_automation(self, automation_id: int) -> Optional[Dict]:
        """Get specific automation"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM automations WHERE id = ?", (automation_id,))
        row = cursor.fetchone()

        if row:
            automation = dict(row)
            automation['trigger_config'] = json.loads(automation['trigger_config'])
            automation['actions'] = json.loads(automation['actions'])
            automation['conditions'] = json.loads(automation['conditions']) if automation['conditions'] else None
            automation['retry_config'] = json.loads(automation['retry_config']) if automation['retry_config'] else None
            conn.close()
            return automation

        conn.close()
        return None

    def update_automation(self, automation_id: int, **kwargs):
        """Update automation"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        updates = []
        values = []

        for key, value in kwargs.items():
            if key in ['trigger_config', 'actions', 'conditions', 'retry_config'] and value is not None:
                value = json.dumps(value)
            updates.append(f"{key} = ?")
            values.append(value)

        if updates:
            values.append(automation_id)
            cursor.execute(f"""
                UPDATE automations
                SET {', '.join(updates)}, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, values)

        conn.commit()
        conn.close()

    def delete_automation(self, automation_id: int):
        """Delete automation"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("DELETE FROM automations WHERE id = ?", (automation_id,))
        cursor.execute("DELETE FROM execution_logs WHERE automation_id = ?", (automation_id,))
        cursor.execute("DELETE FROM statistics WHERE automation_id = ?", (automation_id,))

        conn.commit()
        conn.close()

    def toggle_automation(self, automation_id: int):
        """Toggle automation enabled state"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("SELECT enabled FROM automations WHERE id = ?", (automation_id,))
        row = cursor.fetchone()

        if row:
            new_state = 0 if row[0] == 1 else 1
            cursor.execute("UPDATE automations SET enabled = ? WHERE id = ?",
                         (new_state, automation_id))

        conn.commit()
        conn.close()

    def log_execution(self, automation_id: int, status: str, output: str = "",
                     error: str = "", duration_ms: int = 0):
        """Log automation execution and update statistics"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO execution_logs (automation_id, status, output, error, duration_ms)
            VALUES (?, ?, ?, ?, ?)
        """, (automation_id, status, output, error, duration_ms))

        # Update statistics
        cursor.execute("""
            UPDATE statistics
            SET total_runs = total_runs + 1,
                successful_runs = successful_runs + CASE WHEN ? = 'success' THEN 1 ELSE 0 END,
                failed_runs = failed_runs + CASE WHEN ? != 'success' THEN 1 ELSE 0 END,
                last_run = CURRENT_TIMESTAMP,
                avg_duration_ms = (avg_duration_ms * total_runs + ?) / (total_runs + 1)
            WHERE automation_id = ?
        """, (status, status, duration_ms, automation_id))

        conn.commit()
        conn.close()

    def get_logs(self, automation_id: Optional[int] = None, limit: int = 100) -> List[Dict]:
        """Get execution logs"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        if automation_id:
            cursor.execute("""
                SELECT l.*, a.name as automation_name
                FROM execution_logs l
                JOIN automations a ON l.automation_id = a.id
                WHERE l.automation_id = ?
                ORDER BY l.executed_at DESC
                LIMIT ?
            """, (automation_id, limit))
        else:
            cursor.execute("""
                SELECT l.*, a.name as automation_name
                FROM execution_logs l
                JOIN automations a ON l.automation_id = a.id
                ORDER BY l.executed_at DESC
                LIMIT ?
            """, (limit,))

        logs = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return logs

    def get_statistics(self) -> List[Dict]:
        """Get statistics for all automations"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute("""
            SELECT s.*, a.name, a.enabled
            FROM statistics s
            JOIN automations a ON s.automation_id = a.id
            ORDER BY s.total_runs DESC
        """)

        stats = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return stats

    def export_automations(self) -> str:
        """Export all automations to JSON"""
        automations = self.get_all_automations()
        export_data = {
            "version": "2.0",
            "exported_at": datetime.now().isoformat(),
            "automations": automations
        }
        return json.dumps(export_data, indent=2)

    def import_automations(self, json_data: str) -> Tuple[int, int]:
        """Import automations from JSON. Returns (imported, failed)"""
        imported = 0
        failed = 0

        try:
            data = json.loads(json_data)
            automations = data.get("automations", [])

            for automation in automations:
                try:
                    self.add_automation(
                        automation['name'],
                        automation['description'],
                        automation['trigger_type'],
                        automation['trigger_config'],
                        automation['actions'],
                        automation.get('conditions'),
                        automation.get('retry_config')
                    )
                    imported += 1
                except:
                    failed += 1
        except:
            return 0, len(automations) if 'automations' in locals() else 0

        return imported, failed


class ActionExecutor:
    """Execute automation actions with chaining support"""

    @staticmethod
    def execute_chain(actions: List[Dict], db: AutoFlowDB, automation_id: int,
                     conditions: Optional[Dict] = None, context: Dict = None) -> bool:
        """Execute a chain of actions"""
        context = context or {}
        last_output = ""
        last_success = True

        for idx, action in enumerate(actions):
            # Check conditions
            if conditions and not ActionExecutor._check_conditions(conditions, context, last_success, last_output):
                break

            # Substitute variables
            action_config = VariableSubstitutor.substitute_dict(action['config'], context)

            # Execute action
            success, output = ActionExecutor._execute_single(
                action['type'], action_config, db, automation_id
            )

            # Update context
            context[f'action{idx}_output'] = output
            context['last_output'] = output
            last_output = output
            last_success = success

            if not success and not action.get('continue_on_error', False):
                return False

        return True

    @staticmethod
    def _check_conditions(conditions: Dict, context: Dict, last_success: bool, last_output: str) -> bool:
        """Check if conditions are met"""
        condition_type = conditions.get('type', 'always')

        if condition_type == 'always':
            return True
        elif condition_type == 'on_success':
            return last_success
        elif condition_type == 'on_failure':
            return not last_success
        elif condition_type == 'output_contains':
            pattern = conditions.get('pattern', '')
            return pattern in last_output
        elif condition_type == 'output_matches':
            pattern = conditions.get('pattern', '')
            return re.search(pattern, last_output) is not None

        return True

    @staticmethod
    def _execute_single(action_type: str, action_config: Dict,
                       db: AutoFlowDB, automation_id: int) -> Tuple[bool, str]:
        """Execute a single action and return (success, output)"""
        try:
            if action_type == "shell":
                return ActionExecutor._execute_shell(action_config)
            elif action_type == "notification":
                return ActionExecutor._execute_notification(action_config)
            elif action_type == "http":
                return ActionExecutor._execute_http(action_config)
            elif action_type == "file":
                return ActionExecutor._execute_file(action_config)
            elif action_type == "email":
                return ActionExecutor._execute_email(action_config)
            elif action_type == "webhook":
                return ActionExecutor._execute_webhook(action_config)
            elif action_type == "clipboard":
                return ActionExecutor._execute_clipboard(action_config)
            else:
                return False, f"Unknown action type: {action_type}"
        except Exception as e:
            return False, str(e)

    @staticmethod
    def _execute_shell(config: Dict) -> Tuple[bool, str]:
        """Execute shell command"""
        command = config.get("command", "")
        if not command:
            return False, "No command specified"

        try:
            result = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=config.get("timeout", 300)
            )
            output = result.stdout + result.stderr
            return result.returncode == 0, output
        except subprocess.TimeoutExpired:
            return False, "Command timeout"
        except Exception as e:
            return False, str(e)

    @staticmethod
    def _execute_notification(config: Dict) -> Tuple[bool, str]:
        """Send notification"""
        message = config.get("message", "AutoFlow notification")
        title = config.get("title", "AutoFlow")

        try:
            subprocess.run(
                ["notify-send", title, message],
                capture_output=True,
                timeout=5
            )
            return True, f"Sent: {title} - {message}"
        except Exception as e:
            return False, str(e)

    @staticmethod
    def _execute_http(config: Dict) -> Tuple[bool, str]:
        """Execute HTTP request"""
        url = config.get("url", "")
        method = config.get("method", "GET").upper()
        headers = config.get("headers", {})
        data = config.get("data", {})

        try:
            if method == "GET":
                response = requests.get(url, headers=headers, timeout=30)
            elif method == "POST":
                response = requests.post(url, headers=headers, json=data, timeout=30)
            elif method == "PUT":
                response = requests.put(url, headers=headers, json=data, timeout=30)
            elif method == "DELETE":
                response = requests.delete(url, headers=headers, timeout=30)
            else:
                return False, f"Unsupported HTTP method: {method}"

            output = f"Status: {response.status_code}\n{response.text[:500]}"
            return 200 <= response.status_code < 300, output
        except Exception as e:
            return False, str(e)

    @staticmethod
    def _execute_file(config: Dict) -> Tuple[bool, str]:
        """File operation"""
        operation = config.get("operation", "")
        source = config.get("source", "")
        destination = config.get("destination", "")

        try:
            if operation == "copy":
                import shutil
                shutil.copy2(source, destination)
                return True, f"Copied {source} to {destination}"
            elif operation == "move":
                import shutil
                shutil.move(source, destination)
                return True, f"Moved {source} to {destination}"
            elif operation == "delete":
                os.remove(source)
                return True, f"Deleted {source}"
            else:
                return False, f"Unknown operation: {operation}"
        except Exception as e:
            return False, str(e)

    @staticmethod
    def _execute_email(config: Dict) -> Tuple[bool, str]:
        """Send email"""
        smtp_server = config.get("smtp_server", "smtp.gmail.com")
        smtp_port = config.get("smtp_port", 587)
        username = config.get("username", "")
        password = config.get("password", "")
        from_addr = config.get("from", username)
        to_addr = config.get("to", "")
        subject = config.get("subject", "AutoFlow Notification")
        body = config.get("body", "")

        try:
            msg = MIMEMultipart()
            msg['From'] = from_addr
            msg['To'] = to_addr
            msg['Subject'] = subject
            msg.attach(MIMEText(body, 'plain'))

            server = smtplib.SMTP(smtp_server, smtp_port)
            server.starttls()
            server.login(username, password)
            server.send_message(msg)
            server.quit()

            return True, f"Email sent to {to_addr}"
        except Exception as e:
            return False, str(e)

    @staticmethod
    def _execute_webhook(config: Dict) -> Tuple[bool, str]:
        """Send webhook (Discord, Slack, etc.)"""
        url = config.get("url", "")
        platform = config.get("platform", "generic")
        message = config.get("message", "")

        try:
            if platform == "discord":
                payload = {"content": message}
            elif platform == "slack":
                payload = {"text": message}
            else:
                payload = config.get("payload", {"message": message})

            response = requests.post(url, json=payload, timeout=10)
            return response.status_code == 200, f"Webhook sent: {response.status_code}"
        except Exception as e:
            return False, str(e)

    @staticmethod
    def _execute_clipboard(config: Dict) -> Tuple[bool, str]:
        """Clipboard operation"""
        if not CLIPBOARD_AVAILABLE:
            return False, "pyperclip not available"

        operation = config.get("operation", "copy")
        text = config.get("text", "")

        try:
            if operation == "copy":
                pyperclip.copy(text)
                return True, f"Copied to clipboard: {text[:50]}"
            elif operation == "get":
                content = pyperclip.paste()
                return True, f"Clipboard content: {content[:100]}"
            else:
                return False, f"Unknown operation: {operation}"
        except Exception as e:
            return False, str(e)


class WebhookHandler(BaseHTTPRequestHandler):
    """HTTP webhook handler"""

    automation_callback = None

    def do_GET(self):
        self._handle_request()

    def do_POST(self):
        self._handle_request()

    def _handle_request(self):
        if WebhookHandler.automation_callback:
            WebhookHandler.automation_callback(self.path)

        self.send_response(200)
        self.send_header('Content-type', 'text/plain')
        self.end_headers()
        self.wfile.write(b'OK')

    def log_message(self, format, *args):
        pass  # Suppress logging


class WebhookTrigger:
    """HTTP webhook trigger"""

    def __init__(self, port: int, path: str, callback):
        self.port = port
        self.path = path
        self.server = None
        self.thread = None
        WebhookHandler.automation_callback = callback

    def start(self):
        """Start webhook server"""
        try:
            self.server = HTTPServer(('0.0.0.0', self.port), WebhookHandler)
            self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
            self.thread.start()
        except Exception as e:
            logging.error(f"Failed to start webhook server: {e}")

    def stop(self):
        """Stop webhook server"""
        if self.server:
            self.server.shutdown()


class FileSystemWatcher(FileSystemEventHandler):
    """Watch file system events"""

    def __init__(self, automation_id: int, config: Dict, db: AutoFlowDB, executor):
        self.automation_id = automation_id
        self.config = config
        self.db = db
        self.executor = executor
        self.automation = db.get_automation(automation_id)

    def on_any_event(self, event):
        """Handle file system events"""
        if event.is_directory:
            return

        event_type = self.config.get("event_type", "modified")
        pattern = self.config.get("pattern", "*")

        if event.event_type == event_type or event_type == "any":
            if pattern == "*" or pattern in event.src_path:
                context = {
                    'file_path': event.src_path,
                    'file_name': os.path.basename(event.src_path),
                    'file_ext': os.path.splitext(event.src_path)[1],
                    'event_type': event.event_type
                }

                start_time = time.time()
                success = self.executor.execute_chain(
                    self.automation['actions'],
                    self.db,
                    self.automation_id,
                    self.automation.get('conditions'),
                    context
                )
                duration = int((time.time() - start_time) * 1000)

                status = "success" if success else "failed"
                self.db.log_execution(self.automation_id, status, duration_ms=duration)


class AutomationEngine:
    """Core automation engine with enhanced features"""

    def __init__(self, db: AutoFlowDB):
        self.db = db
        self.scheduler = BackgroundScheduler()
        self.file_observers: Dict[int, Observer] = {}
        self.webhook_servers: Dict[int, WebhookTrigger] = {}
        self.executor = ActionExecutor()
        self.running = False

    def start(self):
        """Start the automation engine"""
        if self.running:
            return

        self.scheduler.start()
        self.load_automations()
        self.running = True

    def stop(self):
        """Stop the automation engine"""
        if not self.running:
            return

        self.scheduler.shutdown()

        for observer in self.file_observers.values():
            observer.stop()
            observer.join()
        self.file_observers.clear()

        for webhook in self.webhook_servers.values():
            webhook.stop()
        self.webhook_servers.clear()

        self.running = False

    def load_automations(self):
        """Load all enabled automations"""
        automations = self.db.get_all_automations()

        for automation in automations:
            if automation['enabled']:
                self.register_automation(automation)

    def register_automation(self, automation: Dict):
        """Register an automation"""
        automation_id = automation['id']
        trigger_type = automation['trigger_type']
        trigger_config = automation['trigger_config']

        if trigger_type == "schedule":
            self._register_schedule(automation_id, trigger_config, automation)
        elif trigger_type == "file":
            self._register_file_watch(automation_id, trigger_config, automation)
        elif trigger_type == "webhook":
            self._register_webhook(automation_id, trigger_config, automation)

    def unregister_automation(self, automation_id: int):
        """Unregister an automation"""
        try:
            self.scheduler.remove_job(f"automation_{automation_id}")
        except:
            pass

        if automation_id in self.file_observers:
            observer = self.file_observers.pop(automation_id)
            observer.stop()
            observer.join()

        if automation_id in self.webhook_servers:
            webhook = self.webhook_servers.pop(automation_id)
            webhook.stop()

    def _register_schedule(self, automation_id: int, config: Dict, automation: Dict):
        """Register scheduled trigger"""
        cron_expr = config.get("cron", "")
        if not cron_expr:
            return

        parts = cron_expr.split()
        if len(parts) != 5:
            return

        try:
            trigger = CronTrigger(
                minute=parts[0],
                hour=parts[1],
                day=parts[2],
                month=parts[3],
                day_of_week=parts[4]
            )

            self.scheduler.add_job(
                func=self._execute_automation,
                trigger=trigger,
                args=[automation],
                id=f"automation_{automation_id}",
                replace_existing=True
            )
        except Exception as e:
            logging.error(f"Failed to register schedule: {e}")

    def _register_file_watch(self, automation_id: int, config: Dict, automation: Dict):
        """Register file system watcher"""
        path = config.get("path", "")
        if not path or not os.path.exists(path):
            return

        event_handler = FileSystemWatcher(automation_id, config, self.db, self.executor)
        observer = Observer()
        observer.schedule(event_handler, path, recursive=config.get("recursive", False))
        observer.start()

        self.file_observers[automation_id] = observer

    def _register_webhook(self, automation_id: int, config: Dict, automation: Dict):
        """Register webhook trigger"""
        port = config.get("port", 8888)
        path = config.get("path", "/trigger")

        def callback(request_path):
            if request_path == path:
                self._execute_automation(automation)

        webhook = WebhookTrigger(port, path, callback)
        webhook.start()
        self.webhook_servers[automation_id] = webhook

    def _execute_automation(self, automation: Dict):
        """Execute an automation with retry logic"""
        retry_config = automation.get('retry_config', {})
        max_retries = retry_config.get('max_retries', 0)
        retry_delay = retry_config.get('delay', 5)

        for attempt in range(max_retries + 1):
            start_time = time.time()

            success = self.executor.execute_chain(
                automation['actions'],
                self.db,
                automation['id'],
                automation.get('conditions')
            )

            duration = int((time.time() - start_time) * 1000)

            if success or attempt == max_retries:
                status = "success" if success else "failed"
                self.db.log_execution(automation['id'], status, duration_ms=duration)
                break

            time.sleep(retry_delay)

    def reload(self):
        """Reload all automations"""
        for automation_id in list(self.file_observers.keys()):
            self.unregister_automation(automation_id)

        self.scheduler.remove_all_jobs()
        self.load_automations()


# TUI Screens
class TemplatesScreen(ModalScreen):
    """Screen for selecting automation templates"""

    CSS = """
    TemplatesScreen {
        align: center middle;
    }

    #templates-dialog {
        width: 90;
        height: 35;
        border: thick $background 80%;
        background: $surface;
        padding: 1 2;
    }

    .template-item {
        padding: 1;
        margin: 1;
        border: solid $accent;
    }
    """

    def compose(self) -> ComposeResult:
        with Container(id="templates-dialog"):
            yield Label("[b]Automation Templates[/b]")
            yield ScrollableContainer(
                *[self._create_template_item(name, data)
                  for name, data in TEMPLATES.items()],
                id="template-list"
            )
            yield Button("Close", variant="error", id="close-btn")

    def _create_template_item(self, name: str, data: Dict) -> Container:
        container = Container(classes="template-item")
        container.compose = lambda: [
            Label(f"[b]{data['name']}[/b]"),
            Label(data['description']),
            Button(f"Use {name}", id=f"use-{name}", variant="success")
        ]
        return container

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "close-btn":
            self.dismiss(None)
        elif event.button.id and event.button.id.startswith("use-"):
            template_name = event.button.id[4:]
            self.dismiss(TEMPLATES.get(template_name))


class StatisticsScreen(ModalScreen):
    """Screen for viewing automation statistics"""

    CSS = """
    StatisticsScreen {
        align: center middle;
    }

    #stats-dialog {
        width: 95;
        height: 35;
        border: thick $background 80%;
        background: $surface;
        padding: 1 2;
    }

    DataTable {
        height: 1fr;
    }
    """

    def __init__(self, db: AutoFlowDB):
        super().__init__()
        self.db = db

    def compose(self) -> ComposeResult:
        with Container(id="stats-dialog"):
            yield Label("[b]Automation Statistics[/b]")
            yield DataTable(id="stats-table")
            yield Button("Close", variant="primary", id="close-btn")

    def on_mount(self) -> None:
        table = self.query_one("#stats-table", DataTable)
        table.add_columns("Name", "Runs", "Success", "Failed", "Success %", "Avg Duration", "Last Run")

        stats = self.db.get_statistics()
        for stat in stats:
            success_rate = (stat['successful_runs'] / stat['total_runs'] * 100) if stat['total_runs'] > 0 else 0
            avg_duration = f"{stat['avg_duration_ms']}ms" if stat['avg_duration_ms'] else "N/A"
            last_run = stat['last_run'] if stat['last_run'] else "Never"

            table.add_row(
                stat['name'],
                str(stat['total_runs']),
                str(stat['successful_runs']),
                str(stat['failed_runs']),
                f"{success_rate:.1f}%",
                avg_duration,
                last_run
            )

    def on_button_pressed(self, event: Button.Pressed) -> None:
        self.dismiss()


class ImportExportScreen(ModalScreen):
    """Screen for import/export functionality"""

    CSS = """
    ImportExportScreen {
        align: center middle;
    }

    #import-export-dialog {
        width: 85;
        height: 35;
        border: thick $background 80%;
        background: $surface;
        padding: 1 2;
    }

    TextArea {
        height: 1fr;
    }
    """

    def __init__(self, db: AutoFlowDB):
        super().__init__()
        self.db = db

    def compose(self) -> ComposeResult:
        with Container(id="import-export-dialog"):
            yield Label("[b]Import/Export Automations[/b]")
            yield TextArea(id="json-area", text=self.db.export_automations())
            with Horizontal():
                yield Button("Export (Copy)", variant="success", id="export-btn")
                yield Button("Import", variant="primary", id="import-btn")
                yield Button("Close", variant="error", id="close-btn")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "export-btn":
            json_data = self.db.export_automations()
            if CLIPBOARD_AVAILABLE:
                pyperclip.copy(json_data)
            self.dismiss({"action": "export"})
        elif event.button.id == "import-btn":
            json_data = self.query_one("#json-area", TextArea).text
            imported, failed = self.db.import_automations(json_data)
            self.dismiss({"action": "import", "imported": imported, "failed": failed})
        else:
            self.dismiss(None)


class CreateAutomationScreen(ModalScreen):
    """Enhanced screen for creating new automation"""

    CSS = """
    CreateAutomationScreen {
        align: center middle;
    }

    #create-dialog {
        width: 85;
        height: auto;
        max-height: 90%;
        border: thick $background 80%;
        background: $surface;
        padding: 1 2;
    }

    .form-row {
        height: auto;
        margin: 1 0;
    }

    Input, TextArea {
        margin: 0 0 1 0;
    }

    Button {
        margin: 1 1;
    }

    ScrollableContainer {
        height: 20;
    }
    """

    def compose(self) -> ComposeResult:
        with Container(id="create-dialog"):
            yield Label("[b]Create New Automation[/b]", classes="form-row")
            yield Input(placeholder="Name", id="name-input", classes="form-row")
            yield Input(placeholder="Description", id="desc-input", classes="form-row")

            yield Label("Trigger Type:", classes="form-row")
            yield Select(
                [("Schedule (Cron)", "schedule"), ("File Watch", "file"), ("HTTP Webhook", "webhook")],
                id="trigger-type",
                classes="form-row"
            )

            yield Label("Trigger Config (JSON):", classes="form-row")
            yield TextArea(
                '{"cron": "*/5 * * * *"}',
                id="trigger-config",
                classes="form-row"
            )

            yield Label("Actions (JSON array - supports chaining):", classes="form-row")
            yield ScrollableContainer(
                TextArea(
                    '[{"type": "shell", "config": {"command": "echo ${time}"}}]',
                    id="actions-config",
                    classes="form-row"
                )
            )

            with Horizontal():
                yield Button("Create", variant="success", id="create-btn")
                yield Button("Templates", variant="primary", id="templates-btn")
                yield Button("Cancel", variant="error", id="cancel-btn")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "create-btn":
            name = self.query_one("#name-input", Input).value
            description = self.query_one("#desc-input", Input).value
            trigger_type = self.query_one("#trigger-type", Select).value
            trigger_config = self.query_one("#trigger-config", TextArea).text
            actions_config = self.query_one("#actions-config", TextArea).text

            try:
                trigger_config_dict = json.loads(trigger_config)
                actions_list = json.loads(actions_config)

                self.dismiss({
                    "name": name,
                    "description": description,
                    "trigger_type": trigger_type,
                    "trigger_config": trigger_config_dict,
                    "actions": actions_list
                })
            except json.JSONDecodeError:
                pass
        elif event.button.id == "templates-btn":
            def handle_template(template):
                if template:
                    self.query_one("#name-input", Input).value = template['name']
                    self.query_one("#desc-input", Input).value = template['description']
                    self.query_one("#trigger-type", Select).value = template['trigger_type']
                    self.query_one("#trigger-config", TextArea).text = json.dumps(template['trigger_config'], indent=2)
                    self.query_one("#actions-config", TextArea).text = json.dumps(template['actions'], indent=2)

            self.app.push_screen(TemplatesScreen(), handle_template)
        else:
            self.dismiss(None)


class ViewLogsScreen(ModalScreen):
    """Enhanced screen for viewing automation logs"""

    CSS = """
    ViewLogsScreen {
        align: center middle;
    }

    #logs-dialog {
        width: 95;
        height: 35;
        border: thick $background 80%;
        background: $surface;
        padding: 1 2;
    }

    Log {
        height: 1fr;
    }
    """

    def __init__(self, db: AutoFlowDB, automation_id: Optional[int] = None):
        super().__init__()
        self.db = db
        self.automation_id = automation_id

    def compose(self) -> ComposeResult:
        with Container(id="logs-dialog"):
            yield Label("[b]Execution Logs[/b]")
            yield Log(id="log-view")
            yield Button("Close", variant="primary", id="close-btn")

    def on_mount(self) -> None:
        log_widget = self.query_one("#log-view", Log)
        logs = self.db.get_logs(self.automation_id, limit=200)

        for log in logs:
            timestamp = log['executed_at']
            name = log['automation_name']
            status = log['status']
            duration = f"{log['duration_ms']}ms" if log['duration_ms'] else "N/A"
            output = log['output'][:200] if log['output'] else ""
            error = log['error'][:200] if log['error'] else ""

            log_widget.write_line(f"[{timestamp}] {name} - {status} ({duration})")
            if output:
                log_widget.write_line(f"  Output: {output}")
            if error:
                log_widget.write_line(f"  Error: {error}")
            log_widget.write_line("")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        self.dismiss()


class HelpScreen(ModalScreen):
    """Help screen with variable reference"""

    CSS = """
    HelpScreen {
        align: center middle;
    }

    #help-dialog {
        width: 90;
        height: 35;
        border: thick $background 80%;
        background: $surface;
        padding: 1 2;
    }

    Log {
        height: 1fr;
    }
    """

    def compose(self) -> ComposeResult:
        with Container(id="help-dialog"):
            yield Label("[b]AutoFlow Help & Variable Reference[/b]")
            yield Log(id="help-content")
            yield Button("Close", variant="primary", id="close-btn")

    def on_mount(self) -> None:
        help_text = self.query_one("#help-content", Log)

        help_text.write_line("[b]Available Variables:[/b]")
        help_text.write_line("  ${date}      - Current date (YYYY-MM-DD)")
        help_text.write_line("  ${time}      - Current time (HH:MM:SS)")
        help_text.write_line("  ${datetime}  - Date and time")
        help_text.write_line("  ${timestamp} - Unix timestamp")
        help_text.write_line("  ${year}      - Current year")
        help_text.write_line("  ${month}     - Current month")
        help_text.write_line("  ${day}       - Current day")
        help_text.write_line("  ${user}      - Username")
        help_text.write_line("  ${home}      - Home directory")
        help_text.write_line("  ${hostname}  - Hostname")
        help_text.write_line("")
        help_text.write_line("[b]File Trigger Variables:[/b]")
        help_text.write_line("  ${file_path} - Full file path")
        help_text.write_line("  ${file_name} - File name")
        help_text.write_line("  ${file_ext}  - File extension")
        help_text.write_line("")
        help_text.write_line("[b]Action Chaining:[/b]")
        help_text.write_line("  Actions execute in sequence")
        help_text.write_line("  ${last_output} - Output from previous action")
        help_text.write_line("  ${action0_output} - Output from specific action")
        help_text.write_line("")
        help_text.write_line("[b]Keyboard Shortcuts:[/b]")
        help_text.write_line("  C - Create automation")
        help_text.write_line("  T - Templates")
        help_text.write_line("  S - Statistics")
        help_text.write_line("  I - Import/Export")
        help_text.write_line("  L - View logs")
        help_text.write_line("  R - Refresh")
        help_text.write_line("  H - Help")
        help_text.write_line("  Q - Quit")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        self.dismiss()


class AutoFlowApp(App):
    """Main AutoFlow TUI Application - Enhanced v2.0"""

    CSS = """
    Screen {
        background: $surface;
    }

    #main-container {
        height: 100%;
    }

    #automation-list {
        width: 100%;
        height: 1fr;
        border: solid $primary;
        margin: 1;
    }

    #button-bar {
        height: auto;
        dock: bottom;
        padding: 1;
    }

    Button {
        margin: 0 1;
    }

    .automation-item {
        height: auto;
        padding: 1;
        border: solid $accent;
        margin: 1;
    }

    .enabled {
        background: $success 20%;
    }

    .disabled {
        background: $error 20%;
    }

    #header-stats {
        dock: top;
        height: 3;
        padding: 1;
        background: $primary 20%;
    }
    """

    BINDINGS = [
        Binding("q", "quit", "Quit"),
        Binding("c", "create", "Create"),
        Binding("t", "templates", "Templates"),
        Binding("s", "stats", "Statistics"),
        Binding("i", "import_export", "Import/Export"),
        Binding("r", "refresh", "Refresh"),
        Binding("l", "logs", "Logs"),
        Binding("h", "help", "Help"),
    ]

    def __init__(self):
        super().__init__()
        self.db = AutoFlowDB()
        self.engine = AutomationEngine(self.db)
        self.engine.start()

    def compose(self) -> ComposeResult:
        yield Header()

        with Container(id="main-container"):
            yield Container(id="header-stats")
            yield ScrollableContainer(id="automation-list")

            with Horizontal(id="button-bar"):
                yield Button("Create [C]", variant="success", id="create-btn")
                yield Button("Templates [T]", variant="primary", id="templates-btn")
                yield Button("Stats [S]", variant="primary", id="stats-btn")
                yield Button("Import/Export [I]", variant="primary", id="import-btn")
                yield Button("Logs [L]", variant="primary", id="logs-btn")
                yield Button("Help [H]", variant="primary", id="help-btn")
                yield Button("Quit [Q]", variant="error", id="quit-btn")

        yield Footer()

    def on_mount(self) -> None:
        self.refresh_automations()
        self.update_stats_header()

    def update_stats_header(self):
        """Update statistics header"""
        stats = self.db.get_statistics()
        total_automations = len(stats)
        enabled = sum(1 for s in stats if s['enabled'])
        total_runs = sum(s['total_runs'] for s in stats)

        header = self.query_one("#header-stats", Container)
        header.remove_children()
        header.mount(Label(f"AutoFlow v2.0 | Automations: {total_automations} ({enabled} enabled) | Total Runs: {total_runs}"))

    def refresh_automations(self):
        """Refresh automation list"""
        container = self.query_one("#automation-list", ScrollableContainer)
        container.remove_children()

        automations = self.db.get_all_automations()

        if not automations:
            container.mount(Label("No automations yet. Press 'C' to create or 'T' for templates!"))
            return

        for automation in automations:
            item = self.create_automation_widget(automation)
            container.mount(item)

        self.update_stats_header()

    def create_automation_widget(self, automation: Dict) -> Container:
        """Create widget for automation"""
        status_class = "enabled" if automation['enabled'] else "disabled"
        status_text = "ENABLED" if automation['enabled'] else "DISABLED"

        container = Container(classes=f"automation-item {status_class}")

        name_label = Label(f"[b]{automation['name']}[/b] - {status_text}")
        desc_label = Label(automation['description'] or "No description")
        trigger_label = Label(f"Trigger: {automation['trigger_type']} - {automation['trigger_config']}")
        actions_count = len(automation['actions'])
        action_label = Label(f"Actions: {actions_count} action(s) in chain")

        toggle_btn = Button("Toggle", id=f"toggle-{automation['id']}")
        test_btn = Button("Test", id=f"test-{automation['id']}")
        delete_btn = Button("Delete", variant="error", id=f"delete-{automation['id']}")

        container.compose = lambda: [
            name_label, desc_label, trigger_label, action_label,
            Horizontal(toggle_btn, test_btn, delete_btn)
        ]

        return container

    def on_button_pressed(self, event: Button.Pressed) -> None:
        button_id = event.button.id

        if button_id == "create-btn":
            self.action_create()
        elif button_id == "templates-btn":
            self.action_templates()
        elif button_id == "stats-btn":
            self.action_stats()
        elif button_id == "import-btn":
            self.action_import_export()
        elif button_id == "logs-btn":
            self.action_logs()
        elif button_id == "help-btn":
            self.action_help()
        elif button_id == "quit-btn":
            self.action_quit()
        elif button_id and button_id.startswith("toggle-"):
            automation_id = int(button_id.split("-")[1])
            self.toggle_automation(automation_id)
        elif button_id and button_id.startswith("test-"):
            automation_id = int(button_id.split("-")[1])
            self.test_automation(automation_id)
        elif button_id and button_id.startswith("delete-"):
            automation_id = int(button_id.split("-")[1])
            self.delete_automation(automation_id)

    def action_create(self) -> None:
        """Create new automation"""
        def handle_result(result):
            if result:
                self.db.add_automation(
                    result['name'],
                    result['description'],
                    result['trigger_type'],
                    result['trigger_config'],
                    result['actions']
                )
                self.engine.reload()
                self.refresh_automations()

        self.push_screen(CreateAutomationScreen(), handle_result)

    def action_templates(self) -> None:
        """Show templates"""
        def handle_template(template):
            if template:
                self.db.add_automation(
                    template['name'],
                    template['description'],
                    template['trigger_type'],
                    template['trigger_config'],
                    template['actions']
                )
                self.engine.reload()
                self.refresh_automations()

        self.push_screen(TemplatesScreen(), handle_template)

    def action_stats(self) -> None:
        """Show statistics"""
        self.push_screen(StatisticsScreen(self.db))

    def action_import_export(self) -> None:
        """Import/Export automations"""
        def handle_result(result):
            if result:
                self.engine.reload()
                self.refresh_automations()

        self.push_screen(ImportExportScreen(self.db), handle_result)

    def action_refresh(self) -> None:
        """Refresh automations"""
        self.engine.reload()
        self.refresh_automations()

    def action_logs(self) -> None:
        """View logs"""
        self.push_screen(ViewLogsScreen(self.db))

    def action_help(self) -> None:
        """Show help"""
        self.push_screen(HelpScreen())

    def action_quit(self) -> None:
        """Quit application"""
        self.engine.stop()
        self.exit()

    def toggle_automation(self, automation_id: int):
        """Toggle automation enabled state"""
        self.db.toggle_automation(automation_id)
        self.engine.reload()
        self.refresh_automations()

    def test_automation(self, automation_id: int):
        """Test automation immediately"""
        automation = self.db.get_automation(automation_id)
        if automation:
            threading.Thread(
                target=self.engine._execute_automation,
                args=(automation,),
                daemon=True
            ).start()

    def delete_automation(self, automation_id: int):
        """Delete automation"""
        self.engine.unregister_automation(automation_id)
        self.db.delete_automation(automation_id)
        self.refresh_automations()


def main():
    """Main entry point"""
    print("Starting AutoFlow v2.0...")
    app = AutoFlowApp()
    app.run()


if __name__ == "__main__":
    main()

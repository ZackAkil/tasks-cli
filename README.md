# Minimalist Google Tasks CLI (`tasks`)

A minimalist, high-speed CLI for Google Tasks designed specifically for local LLM (Gemma) consumption and quick developer terminal workflows. 

It is optimized for:
*   **Token Efficiency:** Outputs are pipe-separated (`|`) with no decorative headers, borders, or extra whitespace.
*   **Simplified IDs:** Automatically maps long Google IDs (e.g. `MTI2MzQ1MzI0ND...`) to short, human-friendly proxy keys (e.g., `L1` for lists, `T1` for tasks) persisted globally in `~/.tasks_id_map.json`.
*   **Seamless Integration:** Fully compatible with Google Cloud Application Default Credentials (ADC) auth via the `gcloud` CLI.

---

## Prerequisites & Authentication

To authenticate the CLI with Google Tasks, you must acquire Application Default Credentials (ADC) with the Google Tasks scope:

```bash
gcloud auth application-default login --scopes="https://www.googleapis.com/auth/tasks,openid,https://www.googleapis.com/auth/userinfo.email,https://www.googleapis.com/auth/cloud-platform"
```

The script will automatically detect and load these credentials using standard Google OAuth client libraries.

---

## Installation

To install the CLI globally as the `tasks` command on your system:

```bash
# Make the source file executable
chmod +x tasks_cli.py

# Create a symlink in a directory in your PATH (e.g. ~/.local/bin)
mkdir -p ~/.local/bin
ln -sf "$(pwd)/tasks_cli.py" ~/.local/bin/tasks
```

Verify the installation is successful:
```bash
tasks --help
```

---

## CLI Usage

### Subcommands Reference

#### 1. List Task Lists
Displays all available task lists with simplified IDs. Running `tasks` with no arguments, or `tasks ls`, also defaults to listing lists.
```bash
tasks
# or: tasks ls
```
*Output Format:* `<simplified_list_id>|<title>`
```text
L1|⛰️Todays Tasks
L2|🪓 Aux Work
L3|💡 Demo ideas
```

#### 2. List Tasks inside a List
Displays all tasks inside a list. You can simply pass the list ID as the first argument, or use `tasks ls <list_id>`.
```bash
tasks L1
# or: tasks ls L1
```
*Output Format:* `<simplified_task_id>|<status>|<title>|<notes_escaped>`
```text
T1|needsAction|call for appointment|Hi Zackary,\nplease call bookings team...
T2|needsAction|dbs|
```

#### 3. View Full Task Details
Displays the complete, untruncated details of a specific task (including full multi-line notes). You can pass the task ID as the first argument, or use `tasks show <task_id>`.
```bash
tasks T1
# or: tasks show T1
```
*Output Format:* Human-readable multi-line representation.
```text
ID: T1
List: L1
Status: needsAction
Title: call for appointment
Notes:
Hi Zackary,
please call bookings team...
```

#### 4. Add a Task
Inserts a new task. If list ID is omitted, it defaults to the first list (usually `L1`). You can also specify the list using `--list <list_id>`.
```bash
# Defaults to L1
tasks add "Build tasks agent" --notes "Write script"

# Or explicitly specifying the list:
tasks add L2 "Build tasks agent" --notes "Write script"
```
*Output:* Returns only the newly assigned simplified task ID.
```text
T6
```

#### 5. Update/Patch a Task
Partially updates fields of an existing task. The list ID is resolved automatically from the proxy mapping file, so it is optional.
```bash
tasks patch T6 --status completed --title "Build tasks agent - DONE"
```
*Output:*
```text
OK
```

#### 6. Complete or Reopen a Task
Direct shortcuts to mark a task as completed or needsAction (reopen/todo).
```bash
tasks complete T6
tasks reopen T6
```
*Output:*
```text
OK
```

#### 7. Delete a Task
Permanently deletes a task. The list ID is resolved automatically.
```bash
tasks delete T6
```
*Output:*
```text
OK
```

---

## Advanced Options

### Bypassing Simplified IDs (`--raw`)
If you need to view or interact directly with the long raw Google API IDs, pass the `--raw` flag:
```bash
# List task lists with raw Google IDs
tasks --raw lists

# View tasks using a raw Google list ID
tasks --raw tasks "MTI2MzQ1MzI0NDAzOTYzMzI4MjA6MDow"
```

---

## File Structure

*   `tasks_cli.py` - Source implementation script using `google-api-python-client`.
*   `~/.tasks_id_map.json` - Global state file storing the mapping between short proxy IDs and raw Google IDs.
*   `get_tasks.py` - Legacy Python script verifying read operations.
*   `test_crud.py` - Python script verifying standard library CRUD operations.

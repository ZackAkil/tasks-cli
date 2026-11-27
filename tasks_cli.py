#!/Users/zackakil/Documents/my-tasks/.venv/bin/python3
import sys
import os
import json
import argparse
import google.auth
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

MAP_FILE = os.path.expanduser("~/.tasks_id_map.json")

def load_map():
    if os.path.exists(MAP_FILE):
        try:
            with open(MAP_FILE, "r") as f:
                data = json.load(f)
                if "lists" in data and "tasks" in data:
                    return data
        except Exception:
            pass
    return {"lists": {}, "tasks": {}}

def save_map(id_map):
    try:
        os.makedirs(os.path.dirname(MAP_FILE), exist_ok=True)
        with open(MAP_FILE, "w") as f:
            json.dump(id_map, f, indent=2)
    except Exception:
        pass

def resolve_list_id(service, list_id, id_map, simplify):
    if simplify:
        if not id_map.get("lists"):
            id_map = ensure_lists_mapped(service, id_map, simplify)
        if list_id in id_map["lists"]:
            return id_map["lists"][list_id]
    return list_id

def resolve_task_with_list(task_id, id_map, simplify):
    if not simplify:
        return task_id, None
    if task_id in id_map["tasks"]:
        v = id_map["tasks"][task_id]
        if isinstance(v, dict):
            return v.get("id"), v.get("list_id")
        return v, None  # Old format string
    return task_id, None

def resolve_task_id(task_id, id_map, simplify):
    real_id, _ = resolve_task_with_list(task_id, id_map, simplify)
    return real_id

def resolve_list_and_task(service, list_id, task_id, id_map, simplify):
    real_task_id, parent_list_id = resolve_task_with_list(task_id, id_map, simplify)
    
    if list_id is not None:
        real_list_id = resolve_list_id(service, list_id, id_map, simplify)
    else:
        if parent_list_id is not None:
            real_list_id = parent_list_id
        else:
            if simplify and task_id.startswith("T"):
                print(f"ERROR: Task {task_id} has no associated list ID in your map file.\n"
                      f"Please specify the list ID (e.g., tasks command <list_id> {task_id})\n"
                      f"or list the tasks in its list first (e.g., tasks <list_id>) to populate the mapping.", file=sys.stderr)
            else:
                print(f"ERROR: A list ID must be specified for task '{task_id}'.", file=sys.stderr)
            sys.exit(1)
            
    return real_list_id, real_task_id

def ensure_lists_mapped(service, id_map, simplify):
    if simplify and not id_map.get("lists"):
        data = service.tasklists().list().execute()
        items = data.get('items', [])
        update_lists_map(items, id_map, simplify)
        return load_map()
    return id_map

def update_lists_map(items, id_map, simplify):
    if not simplify:
        return
    reverse_map = {v: k for k, v in id_map["lists"].items()}
    new_lists = {}
    next_idx = 1
    
    for item in items:
        long_id = item["id"]
        if long_id in reverse_map:
            short_id = reverse_map[long_id]
            new_lists[short_id] = long_id
        else:
            while f"L{next_idx}" in new_lists or f"L{next_idx}" in reverse_map.values():
                next_idx += 1
            short_id = f"L{next_idx}"
            new_lists[short_id] = long_id
            
    id_map["lists"] = new_lists
    save_map(id_map)

def update_tasks_map(items, real_list_id, id_map, simplify):
    if not simplify:
        return
    reverse_map = {}
    for k, v in id_map["tasks"].items():
        if isinstance(v, dict):
            reverse_map[v["id"]] = k
        else:
            reverse_map[v] = k
            
    new_tasks = {}
    next_idx = 1
    
    for item in items:
        long_id = item["id"]
        if long_id in reverse_map:
            short_id = reverse_map[long_id]
            new_tasks[short_id] = {"id": long_id, "list_id": real_list_id}
        else:
            while f"T{next_idx}" in new_tasks or f"T{next_idx}" in reverse_map.values():
                next_idx += 1
            short_id = f"T{next_idx}"
            new_tasks[short_id] = {"id": long_id, "list_id": real_list_id}
            
    id_map["tasks"].update(new_tasks)
    save_map(id_map)

def register_new_task(long_id, real_list_id, id_map, simplify):
    if not simplify:
        return long_id
    reverse_map = {}
    for k, v in id_map["tasks"].items():
        if isinstance(v, dict):
            reverse_map[v["id"]] = k
        else:
            reverse_map[v] = k
            
    if long_id in reverse_map:
        short_id = reverse_map[long_id]
        id_map["tasks"][short_id] = {"id": long_id, "list_id": real_list_id}
        save_map(id_map)
        return short_id
    
    next_idx = 1
    while f"T{next_idx}" in id_map["tasks"]:
        next_idx += 1
    short_id = f"T{next_idx}"
    id_map["tasks"][short_id] = {"id": long_id, "list_id": real_list_id}
    save_map(id_map)
    return short_id

def get_service():
    credentials, _ = google.auth.default(scopes=['https://www.googleapis.com/auth/tasks'])
    return build('tasks', 'v1', credentials=credentials, cache_discovery=False)

def list_lists(service, id_map, simplify):
    data = service.tasklists().list().execute()
    items = data.get('items', [])
    update_lists_map(items, id_map, simplify)
    
    # Reload map to get the newly assigned IDs
    id_map = load_map()
    reverse_map = {v: k for k, v in id_map["lists"].items()}
    
    for item in items:
        print_id = reverse_map.get(item['id'], item['id']) if simplify else item['id']
        print(f"{print_id}|{item.get('title', '')}")

def list_tasks(service, list_id, id_map, simplify):
    real_list_id = resolve_list_id(service, list_id, id_map, simplify)
    data = service.tasks().list(tasklist=real_list_id).execute()
    items = data.get('items', [])
    update_tasks_map(items, real_list_id, id_map, simplify)
    
    # Reload map to get the newly assigned IDs
    id_map = load_map()
    reverse_map = {}
    for k, v in id_map["tasks"].items():
        if isinstance(v, dict):
            reverse_map[v["id"]] = k
        else:
            reverse_map[v] = k
    
    for item in items:
        print_id = reverse_map.get(item['id'], item['id']) if simplify else item['id']
        raw_notes = item.get('notes', '')
        truncated = raw_notes[:80] + "..." if len(raw_notes) > 80 else raw_notes
        notes = truncated.replace('\n', '\\n')
        print(f"{print_id}|{item.get('status', '')}|{item.get('title', '')}|{notes}")

def show_task_details(service, task_id, id_map, simplify):
    real_list_id, real_task_id = resolve_list_and_task(service, None, task_id, id_map, simplify)
    task = service.tasks().get(tasklist=real_list_id, task=real_task_id).execute()
    
    # Reload map to get short IDs
    id_map = load_map()
    reverse_lists = {v: k for k, v in id_map["lists"].items()}
    reverse_tasks = {}
    for k, v in id_map["tasks"].items():
        if isinstance(v, dict):
            reverse_tasks[v["id"]] = k
        else:
            reverse_tasks[v] = k
            
    short_task_id = reverse_tasks.get(task['id'], task['id']) if simplify else task['id']
    short_list_id = reverse_lists.get(real_list_id, real_list_id) if simplify else real_list_id
    
    print(f"ID: {short_task_id}")
    print(f"List: {short_list_id}")
    print(f"Status: {task.get('status', '')}")
    print(f"Title: {task.get('title', '')}")
    print("Notes:")
    print(task.get('notes', ''))

def add_task(service, list_id, title, notes, id_map, simplify):
    real_list_id = resolve_list_id(service, list_id, id_map, simplify)
    body = {"title": title}
    if notes:
        body["notes"] = notes
    task = service.tasks().insert(tasklist=real_list_id, body=body).execute()
    print_id = register_new_task(task['id'], real_list_id, id_map, simplify)
    print(print_id)

def patch_task(service, list_id, task_id, title, notes, status, id_map, simplify):
    real_list_id, real_task_id = resolve_list_and_task(service, list_id, task_id, id_map, simplify)
    
    body = {}
    if title is not None:
        body["title"] = title
    if notes is not None:
        body["notes"] = notes
    if status is not None:
        body["status"] = status
        
    if not body:
        print("ERROR: Nothing to patch", file=sys.stderr)
        sys.exit(1)
        
    service.tasks().patch(tasklist=real_list_id, task=real_task_id, body=body).execute()
    register_new_task(real_task_id, real_list_id, id_map, simplify)
    print("OK")

def delete_task(service, list_id, task_id, id_map, simplify):
    real_list_id, real_task_id = resolve_list_and_task(service, list_id, task_id, id_map, simplify)
    service.tasks().delete(tasklist=real_list_id, task=real_task_id).execute()
    print("OK")

def parse_flags(args_list):
    positional = []
    options = {}
    i = 0
    while i < len(args_list):
        arg = args_list[i]
        if arg.startswith("-"):
            if i + 1 < len(args_list) and not args_list[i+1].startswith("-"):
                options[arg] = args_list[i+1]
                i += 2
            else:
                options[arg] = True
                i += 1
        else:
            positional.append(arg)
            i += 1
    return positional, options

def print_help():
    help_text = """Minimalist Google Tasks CLI designed for LLM and quick command-line use.
By default, maps long Google IDs to short keys (e.g. L1 for lists, T1 for tasks)
persisted in ~/.tasks_id_map.json.

Usage:
  tasks                                      List all task lists
  tasks ls                                   List all task lists
  tasks lists                                List all task lists
  
  tasks <list_id>                            List tasks in a list (e.g. L1)
  tasks ls <list_id>                         List tasks in a list (e.g. L1)
  tasks show <list_id>                       List tasks in a list (e.g. L1)
  tasks view <list_id>                       List tasks in a list (e.g. L1)
  
  tasks add [<list_id>] <title> [--notes <notes>] [--list <list_id>]
                                             Add a task (defaults to first list L1 if omitted)
                                             
  tasks patch [<list_id>] <task_id> [--title <title>] [--notes <notes>] [--status <status>]
                                             Update fields of a task
  tasks edit [<list_id>] <task_id> [--title <title>] [--notes <notes>]
                                             Alias for patch
                                             
  tasks complete [<list_id>] <task_id>       Mark task as completed
  tasks reopen [<list_id>] <task_id>         Mark task as needsAction
  tasks todo [<list_id>] <task_id>           Mark task as needsAction
  
  tasks delete [<list_id>] <task_id>         Delete a task

Options:
  --raw                                      Bypass short L1/T1 proxy IDs (use raw Google IDs)
  -h, --help                                 Show this help message

Examples:
  tasks                                      # Lists all lists (L1|⛰️Todays Tasks, L2|Aux, etc.)
  tasks L1                                   # Lists tasks in list L1 (T1|needsAction|Buy milk)
  tasks add "Buy eggs"                       # Adds task to L1
  tasks add L2 "Work out"                    # Adds task to L2
  tasks complete T1                          # Completes task T1 (across any list)
  tasks delete T2                            # Deletes task T2 (across any list)
"""
    print(help_text)

def main():
    if any(h in sys.argv for h in ["-h", "--help"]):
        print_help()
        sys.exit(0)
        
    simplify = True
    if "--raw" in sys.argv:
        simplify = False
        sys.argv.remove("--raw")
        
    id_map = load_map()
    
    args = sys.argv[1:]
    if not args:
        try:
            service = get_service()
            list_lists(service, id_map, simplify)
        except Exception as e:
            print(f"ERROR: {e}", file=sys.stderr)
            sys.exit(1)
        sys.exit(0)
        
    cmd = args[0]
    
    try:
        service = get_service()
        id_map = ensure_lists_mapped(service, id_map, simplify)
        
        subcommands = ["lists", "ls", "show", "view", "tasks", "add", "patch", "edit", "complete", "reopen", "todo", "delete"]
        
        if cmd not in subcommands:
            if len(args) == 1:
                is_task = (cmd.startswith("T") and cmd[1:].isdigit()) or cmd in id_map["tasks"]
                if is_task:
                    show_task_details(service, cmd, id_map, simplify)
                else:
                    list_tasks(service, cmd, id_map, simplify)
            else:
                print(f"ERROR: Unknown subcommand or invalid arguments: {' '.join(args)}", file=sys.stderr)
                print("Run 'tasks --help' for usage instructions.", file=sys.stderr)
                sys.exit(1)
            sys.exit(0)
            
        positional, options = parse_flags(args[1:])
        
        if cmd in ["lists"]:
            list_lists(service, id_map, simplify)
            
        elif cmd == "ls":
            if positional:
                list_tasks(service, positional[0], id_map, simplify)
            else:
                list_lists(service, id_map, simplify)
                
        elif cmd in ["show", "view"]:
            if not positional:
                print(f"ERROR: Please specify a list ID or task ID (e.g. tasks {cmd} L1 or tasks {cmd} T1)", file=sys.stderr)
                sys.exit(1)
            target = positional[0]
            is_task = (target.startswith("T") and target[1:].isdigit()) or target in id_map["tasks"]
            if is_task:
                show_task_details(service, target, id_map, simplify)
            else:
                list_tasks(service, target, id_map, simplify)
                
        elif cmd == "tasks":
            if not positional:
                print("ERROR: Please specify a list ID (e.g. tasks tasks L1)", file=sys.stderr)
                sys.exit(1)
            list_tasks(service, positional[0], id_map, simplify)
            
        elif cmd == "add":
            title = None
            list_id = options.get("--list") or options.get("-l")
            notes = options.get("--notes") or options.get("-n")
            
            if len(positional) == 2:
                if list_id is not None:
                    print("ERROR: Cannot specify list ID as both positional argument and option flag.", file=sys.stderr)
                    sys.exit(1)
                list_id = positional[0]
                title = positional[1]
            elif len(positional) == 1:
                title = positional[0]
            else:
                print("ERROR: Usage: tasks add [<list_id>] <title> [--notes <notes>] [--list <list_id>]", file=sys.stderr)
                sys.exit(1)
                
            if list_id is None:
                if simplify and id_map.get("lists"):
                    list_id = sorted(id_map["lists"].keys())[0]
                else:
                    print("ERROR: Must specify list ID (e.g., tasks add L1 'title' or tasks add 'title' --list L1)", file=sys.stderr)
                    sys.exit(1)
                    
            add_task(service, list_id, title, notes, id_map, simplify)
            
        elif cmd in ["patch", "edit"]:
            list_id = None
            task_id = None
            title = options.get("--title") or options.get("-t")
            notes = options.get("--notes") or options.get("-n")
            status = options.get("--status") or options.get("-s")
            
            if len(positional) == 2:
                list_id = positional[0]
                task_id = positional[1]
            elif len(positional) == 1:
                task_id = positional[0]
            else:
                print(f"ERROR: Usage: tasks {cmd} [<list_id>] <task_id> [--title <title>] [--notes <notes>] [--status <status>]", file=sys.stderr)
                sys.exit(1)
                
            patch_task(service, list_id, task_id, title, notes, status, id_map, simplify)
            
        elif cmd == "complete":
            list_id = None
            task_id = None
            if len(positional) == 2:
                list_id = positional[0]
                task_id = positional[1]
            elif len(positional) == 1:
                task_id = positional[0]
            else:
                print("ERROR: Usage: tasks complete [<list_id>] <task_id>", file=sys.stderr)
                sys.exit(1)
                
            patch_task(service, list_id, task_id, None, None, "completed", id_map, simplify)
            
        elif cmd in ["reopen", "todo"]:
            list_id = None
            task_id = None
            if len(positional) == 2:
                list_id = positional[0]
                task_id = positional[1]
            elif len(positional) == 1:
                task_id = positional[0]
            else:
                print(f"ERROR: Usage: tasks {cmd} [<list_id>] <task_id>", file=sys.stderr)
                sys.exit(1)
                
            patch_task(service, list_id, task_id, None, None, "needsAction", id_map, simplify)
            
        elif cmd == "delete":
            list_id = None
            task_id = None
            if len(positional) == 2:
                list_id = positional[0]
                task_id = positional[1]
            elif len(positional) == 1:
                task_id = positional[0]
            else:
                print("ERROR: Usage: tasks delete [<list_id>] <task_id>", file=sys.stderr)
                sys.exit(1)
                
            delete_task(service, list_id, task_id, id_map, simplify)
            
    except HttpError as e:
        print(f"ERROR: {e.reason if hasattr(e, 'reason') else e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()

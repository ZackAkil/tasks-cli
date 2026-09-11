#!/usr/bin/env python3
import sys
import google.auth
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

def main():
    try:
        # Load credentials using Application Default Credentials with Tasks scope
        credentials, _ = google.auth.default(scopes=['https://www.googleapis.com/auth/tasks'])
        
        # Build the Tasks service
        service = build('tasks', 'v1', credentials=credentials)
        
        # Fetch task lists
        lists_data = service.tasklists().list().execute()
        task_lists = lists_data.get('items', [])
        
        if not task_lists:
            print("No task lists found.")
            return
            
        print(f"\nFound {len(task_lists)} Task Lists:")
        print("=" * 40)
        
        for tlist in task_lists:
            list_title = tlist.get('title', 'Untitled List')
            list_id = tlist.get('id')
            print(f"\n\033[1;34m{list_title}\033[0m (ID: {list_id})")
            print("-" * 40)
            
            # Fetch tasks in this list
            tasks_data = service.tasks().list(tasklist=list_id).execute()
            tasks = tasks_data.get('items', [])
            
            if not tasks:
                print("  (No tasks in this list)")
                continue
                
            for task in tasks:
                status_char = "☑" if task.get('status') == 'completed' else "☐"
                title = task.get('title', '(No Title)')
                print(f"  {status_char} {title}")
                notes = task.get('notes')
                if notes:
                    indented_notes = "\n".join(f"      {line}" for line in notes.splitlines())
                    print(f"\033[3m{indented_notes}\033[0m")
                    
    except HttpError as e:
        print(f"Google Tasks API HTTP Error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        print("Please ensure you have run: gcloud auth application-default login --scopes=\"https://www.googleapis.com/auth/tasks,openid,https://www.googleapis.com/auth/userinfo.email,https://www.googleapis.com/auth/cloud-platform\"", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()

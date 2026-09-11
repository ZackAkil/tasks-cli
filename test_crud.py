#!/usr/bin/env python3
import sys
import google.auth
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

def main():
    try:
        print("Loading Application Default Credentials...")
        credentials, _ = google.auth.default(scopes=['https://www.googleapis.com/auth/tasks'])
        service = build('tasks', 'v1', credentials=credentials)
        
        # 1. READ: Find the "⛰️Todays Tasks" or "Gemini" task list
        print("\n[READ] Fetching task lists...")
        lists_data = service.tasklists().list().execute()
        
        target_list = None
        for tlist in lists_data.get('items', []):
            if "Todays Tasks" in tlist.get('title', '') or "Gemini" in tlist.get('title', ''):
                target_list = tlist
                break
                
        if not target_list:
            if lists_data.get('items'):
                target_list = lists_data['items'][0]
            else:
                print("Error: No task lists found.")
                sys.exit(1)
                
        list_id = target_list['id']
        list_title = target_list['title']
        print(f"Using list: '{list_title}' (ID: {list_id})")
        
        # 2. CREATE: Insert a new task
        print("\n[CREATE] Creating a test task...")
        task_payload = {
            "title": "Temp CRUD Test Task (google-api-client)",
            "notes": "Created by Antigravity agent using google-api-python-client."
        }
        created_task = service.tasks().insert(tasklist=list_id, body=task_payload).execute()
        task_id = created_task.get('id')
        print(f"Created task successfully! ID: {task_id}")
        
        # 3. READ: Get the specific task
        print(f"\n[READ] Retrieving task {task_id}...")
        retrieved_task = service.tasks().get(tasklist=list_id, task=task_id).execute()
        print("Retrieved task details:")
        print(f"  Title: {retrieved_task.get('title')}")
        print(f"  Notes: {retrieved_task.get('notes')}")
        print(f"  Status: {retrieved_task.get('status')}")
        
        # 4. UPDATE: Patch the task (mark completed & change title)
        print(f"\n[UPDATE] Patching task {task_id}...")
        patch_payload = {
            "title": "Temp CRUD Test Task (google-api-client) - COMPLETED",
            "status": "completed"
        }
        updated_task = service.tasks().patch(tasklist=list_id, task=task_id, body=patch_payload).execute()
        print("Updated task details:")
        print(f"  Title: {updated_task.get('title')}")
        print(f"  Status: {updated_task.get('status')}")
        
        # 5. DELETE: Delete the task
        print(f"\n[DELETE] Deleting task {task_id}...")
        service.tasks().delete(tasklist=list_id, task=task_id).execute()
        print("Deleted task successfully!")
        
        print("\nAll CRUD operations verified successfully using google-api-python-client!")
        
    except HttpError as e:
        print(f"Google Tasks API HTTP Error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()

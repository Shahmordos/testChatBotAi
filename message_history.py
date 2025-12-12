chat_history = {}
user_access = {}
MAX_HISTORY = 5

def get_history(user_id):
    return chat_history.get(user_id, [])

def add_message(user_id, role, content):
    if user_id not in chat_history:
        chat_history[user_id] = []
    
    chat_history[user_id].append({"role": role, "content": content})
    
    if len(chat_history[user_id]) > MAX_HISTORY * 2:
        chat_history[user_id] = chat_history[user_id][-(MAX_HISTORY * 2):]

def check_access(user_id):
    return user_access.get(user_id, False)

def grant_access(user_id):
    user_access[user_id] = True
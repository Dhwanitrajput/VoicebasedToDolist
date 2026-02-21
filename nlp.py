import dateparser

def extract_details(text):
    text = text.lower()

    priority = "Medium"
    if "high" in text:
        priority = "High"
    elif "low" in text:
        priority = "Low"

    date = dateparser.parse(text)
    if date:
        due_date = date.strftime("%Y-%m-%d")
    else:
        due_date = None

    return priority, due_date

def parse_intent(text):
    text = text.lower().strip()
    if text.startswith("add"):
        return "add", text[3:].strip()
    elif text.startswith("remove") or text.startswith("delete"):
        return "delete", text.replace("remove", "", 1).replace("delete", "", 1).strip()
    elif text.startswith("update") or text.startswith("complete"):
        return "complete", text.replace("update", "", 1).replace("complete", "", 1).strip()
    return "add", text

python
try:
    item = q.get(timeout=1)
except queue.Empty:
    break
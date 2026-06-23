python
import threading
import queue
import time

q = queue.Queue()

def producer():
    for i in range(10):
        q.put(i)
        time.sleep(0.1)
    q.put(None)

def consumer():
    while True:
        try:
            item = q.get(timeout=1) 
            if item is None:
                q.task_done()
                break
            print(f"Обработано: {item}")
            q.task_done()  
        except queue.Empty:
            break  

t1 = threading.Thread(target=producer)
t2 = threading.Thread(target=consumer)

t1.start()
t2.start()
t1.join()
t2.join()
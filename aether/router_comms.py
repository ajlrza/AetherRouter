import asyncio

lock = asyncio.Lock()
queue: asyncio.Queue = asyncio.Queue()

async def UpdateRouterStatus(status: str = None, layer: str = None) -> bool:

    if (not status and not layer):
        print("No status and layer were passed.")
        return False

    await lock.acquire()

    try:
        global queue
        RouterStatus = RouterStatus()

        if (status and layer):
            await queue.put(
                {"Status": status, "Layer": layer}
            )

        elif (not layer and status):
            await queue.put({"Status": status})

        elif (not status and layer):
            await queue.put({"Layer": layer})

    except Exception as e:
        assert e
        lock.release()
        return False

    lock.release()
    return True

async def ReadRouterStatus(status: str = None, layer: str = None) -> bool:

    if (not status and not layer):
        print("No status and layer were passed.")
        return False

    await lock.acquire()

    global queue
    current_router_queue: dict[str, str] = await queue.get()

    if (status and layer):

        try:
            assert current_router_queue['Status'] == status
            assert current_router_queue['Layer'] == layer
            queue.task_done()

        except:
            print(f"Current Router Status: {current_router_queue['Status']}, Current Router Layer: {current_router_queue['Layer']}" )
            lock.release()
            return False

    elif (not layer and status):
        
        try:
            assert current_router_queue['Status'] == status
            queue.task_done()

        except:
            print(f"Current Router Status: {current_router_queue['Status']}")
            lock.release()
            return False
        
    elif (not status and layer):

        try:
            assert current_router_queue['Layer'] == layer
            queue.task_done()

        except:
            print(f"Current Router Layer: {current_router_queue['Layer']}")
            lock.release()
            return False

    lock.release()
    return True
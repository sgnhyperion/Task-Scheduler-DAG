import sys
import heapq
import copy

class Task:
    def __init__(self, task_id, duration, priority=0):
        self.task_id = task_id
        self.duration = duration
        self.priority = priority

        self.dependencies = set()
        self.dependents = set()

        self.resource_requirements = {}

        self.fail_first = False
        self.max_retries = 0
        self.attempts = 0

        # runtime state
        self.status = "PENDING"
        self.start_tick = None
        self.end_tick = None
        self.fail_reason = None

class Resource:
    def __init__(self, name, capacity):
        self.name = name
        self.capacity = capacity
        self.available = capacity

tasks = {}
resources = {}

last_run_tasks = {}
last_run_cycle = None

def find_cycle(tasks):
    visited = set()
    stack = []
    on_stack = set()

    def dfs(node):
        visited.add(node)
        stack.append(node)
        on_stack.add(node)

        # follow dependency edges: dependency -> task
        for nxt in sorted(tasks[node].dependencies):
            if nxt not in visited:
                cycle = dfs(nxt)
                if cycle:
                    return cycle
            elif nxt in on_stack:
                # build cycle
                idx = stack.index(nxt)
                cycle = stack[idx:] + [nxt]

                return cycle

        stack.pop()
        on_stack.remove(node)
        return None

    for node in sorted(tasks.keys()):
        if node not in visited:
            cycle = dfs(node)
            if cycle:
                return cycle

    return None

def topological_order(tasks):
    indegree = {t: 0 for t in tasks}

    for t in tasks.values():
        for dep in t.dependents:
            indegree[dep] += 1

    heap = []

    for t in indegree:
        if indegree[t] == 0:
            heapq.heappush(heap, t)

    order = []

    while heap:
        node = heapq.heappop(heap)
        order.append(node)

        for dep in tasks[node].dependents:
            indegree[dep] -= 1
            if indegree[dep] == 0:
                heapq.heappush(heap, dep)

    return order

def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue

        parts = line.split()
        command = parts[0]

        if command == "TASK":
            task_id = parts[1]
            duration = int(parts[2])
            priority = int(parts[3]) if len(parts) > 3 else 0

            tasks[task_id] = Task(task_id, duration, priority)

        elif command == "DEPEND":
            task_id = parts[1]
            dep_id = parts[2]

            if task_id in tasks and dep_id in tasks:
                tasks[task_id].dependencies.add(dep_id)
                tasks[dep_id].dependents.add(task_id)

        elif command == "RESOURCE":
            name = parts[1]
            capacity = int(parts[2])

            resources[name] = Resource(name, capacity)

        elif command == "REQUIRE":
            task_id = parts[1]
            resource = parts[2]
            amount = int(parts[3])

            if task_id in tasks and resource in resources:
                tasks[task_id].resource_requirements[resource] = amount

        elif command == "RUN":
            global last_run_tasks
            global last_run_cycle

            if not tasks:
                last_run_tasks = {tid: copy.deepcopy(t) for tid, t in tasks.items()}
                last_run_cycle = None
                continue

            cycle = find_cycle(tasks)

            if cycle:
                last_run_cycle = cycle
                print("CYCLE DETECTED:", " -> ".join(cycle))
                last_run_tasks = {tid: copy.deepcopy(t) for tid, t in tasks.items()}
                continue

            run_tasks = {tid: copy.deepcopy(t) for tid, t in tasks.items()}
            last_run_tasks = run_tasks
            last_run_cycle = None

            remaining_deps = {tid: len(t.dependencies) for tid, t in run_tasks.items()}

            run_resources = {name: res.capacity for name, res in resources.items()}

            ready = []
            running = []

            for tid, t in run_tasks.items():
                if remaining_deps[tid] == 0:
                    heapq.heappush(ready, (-t.priority, tid))

            tick = 0

            while True:
                completed_now = []

                while running and running[0][0] <= tick:
                    end_tick, tid = heapq.heappop(running)
                    task = run_tasks[tid]

                    if task.status == "RUNNING":
                        task.status = "COMPLETED"
                        task.end_tick = end_tick
                        completed_now.append(tid)

                        for res, amount in task.resource_requirements.items():
                            if res in run_resources:
                                run_resources[res] += amount

                for tid in sorted(completed_now):
                    print(f"COMPLETED {tid} {run_tasks[tid].end_tick}")

                for tid in completed_now:
                    for dep in run_tasks[tid].dependents:
                        remaining_deps[dep] -= 1
                        if remaining_deps[dep] == 0:
                            heapq.heappush(ready, (-run_tasks[dep].priority, dep))

                deferred_ready = []
                while ready:
                    prio, tid = heapq.heappop(ready)
                    task = run_tasks[tid]

                    if task.status != "PENDING":
                        continue

                    can_start = True
                    for res, amount in task.resource_requirements.items():
                        if amount > run_resources.get(res, 0):
                            can_start = False
                            break

                    if not can_start:
                        deferred_ready.append((prio, tid))
                        continue

                    for res, amount in task.resource_requirements.items():
                        if res in run_resources:
                            run_resources[res] -= amount

                    task.attempts += 1
                    print(f"STARTED {tid} {tick}")

                    if task.fail_first and task.attempts == 1:
                        print(f"FAILED {tid} {tick} failed")

                        # release resources since task didn't actually run
                        for res, amount in task.resource_requirements.items():
                            if res in run_resources:
                                run_resources[res] += amount

                        if task.attempts <= task.max_retries:
                            # FIX 2: push back to ready (not deferred) so retry is at same tick
                            heapq.heappush(ready, (-task.priority, tid))
                        else:
                            task.status = "FAILED"
                            task.fail_reason = "failed"

                            queue = [tid]

                            while queue:
                                failed_tid = queue.pop()

                                for dep in run_tasks[failed_tid].dependents:
                                    dep_task = run_tasks[dep]

                                    if dep_task.status == "PENDING":
                                        dep_task.status = "FAILED"
                                        dep_task.fail_reason = "dependency_failed"
                                        print(f"FAILED {dep} {tick} dependency_failed")
                                        queue.append(dep)

                        continue

                    task.status = "RUNNING"
                    task.start_tick = tick

                    end_tick = tick + task.duration
                    heapq.heappush(running, (end_tick, tid))

                for item in deferred_ready:
                    heapq.heappush(ready, item)

                done = True

                for t in run_tasks.values():
                    if t.status in ("PENDING", "RUNNING"):
                        done = False
                        break
                if done:
                    break

                # FIX 3: jump directly to next event tick instead of always tick += 1
                if running:
                    tick = running[0][0]
                else:
                    tick += 1

            tasks.clear()
            resources.clear()


        elif command == "STATUS":
            task_id = parts[1]

            if task_id not in last_run_tasks:
                print("UNKNOWN TASK")
                continue

            task = last_run_tasks[task_id]

            if task.status == "COMPLETED":
                print(f"{task_id}: COMPLETED {task.start_tick} {task.end_tick}")
            elif task.status == "FAILED":
                print(f"{task_id}: FAILED {task.fail_reason}")
            else:
                print(f"{task_id}: PENDING")


        elif command == "ORDER":
            if last_run_cycle:
                print("CYCLE DETECTED")
                continue

            if not last_run_tasks:
                print("ORDER:")
                continue

            order = topological_order(last_run_tasks)
            print("ORDER:", " ".join(order))


        elif command == "FAIL":
            task_id = parts[1]

            if task_id in tasks:
                tasks[task_id].fail_first = True

        elif command == "RETRY":
            task_id = parts[1]
            retries = int(parts[2])

            if task_id in tasks:
                tasks[task_id].max_retries = retries


        elif command == "END":
            break


if __name__ == "__main__":
    main()
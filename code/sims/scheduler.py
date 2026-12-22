"""Compare scheduling policies on the same jobs. A job is (name, arrival, cpu_time)."""

def simulate(jobs, policy, quantum=1):
    left = {n: cpu for n, _, cpu in jobs}
    arrive = {n: a for n, a, _ in jobs}
    done, first, chart, queue, t, seen = {}, {}, [], [], 0, set()

    def admit(now):
        for n, a, _ in jobs:
            if a <= now and n not in seen:
                seen.add(n)
                queue.append(n)
    admit(0)
    while len(done) < len(jobs):
        if not queue:                                 # idle until the next arrival
            t = min(a for n, a, _ in jobs if n not in seen)
            admit(t)
        if policy in ("SJF", "SRTF"):
            queue.sort(key=lambda n: (left[n], arrive[n]))
        job = queue.pop(0)
        first.setdefault(job, t)
        run = {"FCFS": left[job], "SJF": left[job], "RR": min(quantum, left[job]), "SRTF": 1}[policy]
        chart.append((job, t, t + run))
        t += run
        left[job] -= run
        admit(t)                                      # newcomers join before the preempted job
        if left[job]:
            queue.append(job)
        else:
            done[job] = t
    n = len(jobs)
    turnaround = sum(done[j] - arrive[j] for j in done) / n
    response = sum(first[j] - arrive[j] for j in done) / n
    return chart, turnaround, response

def gantt(chart):
    return "".join(job * (end - start) for job, start, end in chart)

JOBS = [("A", 0, 8), ("B", 1, 4), ("C", 2, 2)]

if __name__ == "__main__":
    print("policy     timeline        turnaround  response")
    for label, policy, q in [("FCFS", "FCFS", 0), ("SJF", "SJF", 0), ("SRTF", "SRTF", 0), ("RR q=2", "RR", 2), ("RR q=1", "RR", 1)]:
        chart, turn, resp = simulate(JOBS, policy, q)
        print(f"{label:9}  {gantt(chart)}  {turn:10.2f}  {resp:8.2f}")

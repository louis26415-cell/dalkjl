"""实验五：用 SimPy 建立与 Flexsim 教学模型相同结构的离散事件仿真模型。

模型结构：源(Source) → 暂存区(Queue，容量25) → 检验台1/2/3(Processor) → 输送机(Conveyor) → 汇(Sink)
  货物到达间隔：normal(20, 2) 秒；货物类型：1、2、3 等概率
  检验时间：exponential(均值 30) 秒；输送机速度 1 米/秒，长度 10 米
  物流路径：类型 i 的货物送到检验台 i
"""
import random
import statistics
import simpy

SIM_TIME = 28800          # 仿真时长：8 小时 = 28800 秒


class Model:
    def __init__(self, seed, arr_mu=20, arr_sd=2, q_cap=25, svc_mean=30, conv_len=10, speed=1):
        self.env = simpy.Environment()
        self.rng = random.Random(seed)
        self.arr_mu, self.arr_sd, self.svc_mean = arr_mu, arr_sd, svc_mean
        self.conv_time = conv_len / speed
        # 暂存区：三个按类型分开的先进先出队列，共用 25 件的容量
        self.space = simpy.Container(self.env, capacity=q_cap, init=q_cap)
        self.lines = {k: simpy.Store(self.env) for k in (1, 2, 3)}
        # 统计量
        self.created = self.done = 0
        self.q_len, self.q_max, self.q_area, self.q_last = 0, 0, 0.0, 0.0
        self.q_trace = [(0.0, 0)]
        self.waits, self.sys_times = [], []
        self.busy = {k: 0.0 for k in (1, 2, 3)}
        self.count = {k: 0 for k in (1, 2, 3)}
        self.blocked = 0.0
        self.env.process(self.source())
        for k in (1, 2, 3):
            self.env.process(self.processor(k))

    def _queue_change(self, delta):
        now = self.env.now
        self.q_area += self.q_len * (now - self.q_last)
        self.q_len += delta
        self.q_last = now
        self.q_max = max(self.q_max, self.q_len)
        self.q_trace.append((now, self.q_len))

    def source(self):
        while True:
            yield self.env.timeout(max(0.0, self.rng.gauss(self.arr_mu, self.arr_sd)))
            item = {"type": self.rng.randint(1, 3), "born": self.env.now}
            self.created += 1
            t0 = self.env.now
            yield self.space.get(1)                  # 暂存区满时，源被阻塞
            self.blocked += self.env.now - t0
            item["enter_q"] = self.env.now
            self._queue_change(+1)
            yield self.lines[item["type"]].put(item)

    def processor(self, k):
        while True:
            item = yield self.lines[k].get()         # 检验台空闲时取本类型的下一件货物
            yield self.space.put(1)
            self._queue_change(-1)
            self.waits.append(self.env.now - item["enter_q"])
            t = self.rng.expovariate(1 / self.svc_mean)
            yield self.env.timeout(t)
            self.busy[k] += t
            self.count[k] += 1
            self.env.process(self.conveyor(item))

    def conveyor(self, item):
        yield self.env.timeout(self.conv_time)     # 输送机为积放式，不限制件数
        self.done += 1
        self.sys_times.append(self.env.now - item["born"])

    def run(self, until=SIM_TIME):
        self.env.run(until=until)
        self.q_area += self.q_len * (until - self.q_last)
        return {
            "产生货物数": self.created,
            "汇接收货物数": self.done,
            "暂存区平均容量": self.q_area / until,
            "暂存区最大容量": self.q_max,
            "暂存区平均等待时间": statistics.mean(self.waits),
            "检验台1利用率": self.busy[1] / until,
            "检验台2利用率": self.busy[2] / until,
            "检验台3利用率": self.busy[3] / until,
            "检验台1检验件数": self.count[1],
            "检验台2检验件数": self.count[2],
            "检验台3检验件数": self.count[3],
            "平均系统逗留时间": statistics.mean(self.sys_times),
            "源被阻塞时间": self.blocked,
        }


def replicate(n=10, **kw):
    """独立重复运行 n 次，返回每次结果及均值、95% 置信区间半宽。"""
    runs = [Model(seed=s, **kw).run() for s in range(1, n + 1)]
    t975 = {5: 2.776, 10: 2.262, 20: 2.093}[n]
    summary = {}
    for key in runs[0]:
        vals = [r[key] for r in runs]
        summary[key] = (statistics.mean(vals), t975 * statistics.stdev(vals) / n ** 0.5)
    return runs, summary


if __name__ == "__main__":
    runs, summary = replicate(10)
    print(f"仿真时长 {SIM_TIME} 秒，独立重复运行 10 次")
    print(f"{'统计项目':<14}{'均值':>10}{'95%置信区间半宽':>16}")
    for k, (m, h) in summary.items():
        print(f"{k:<14}{m:>10.3f}{h:>16.3f}")

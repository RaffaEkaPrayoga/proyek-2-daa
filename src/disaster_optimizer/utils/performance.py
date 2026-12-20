import gc
import statistics
import time
import tracemalloc


class RecursionTracker:
    """Mencatat kedalaman rekursi maksimum."""

    def __init__(self):
        self.max_depth = 0

    def reset(self):
        self.max_depth = 0

    def record(self, depth):
        if depth > self.max_depth:
            self.max_depth = depth


class PerformanceMonitor:

    @staticmethod
    def measure(function, *args, **kwargs):
        tracing_was_active = tracemalloc.is_tracing()

        if not tracing_was_active:
            tracemalloc.start()

        try:
            start_time = time.perf_counter()

            result = function(*args, **kwargs)

            end_time = time.perf_counter()

            current_memory, peak_memory = (
                tracemalloc.get_traced_memory()
            )

            # Ambil tracker dari objek algoritma jika tersedia.
            algorithm = getattr(function, "__self__", None)
            tracker = getattr(
                algorithm, "recursion_tracker", None
            )

            recursion_depth = (
                tracker.max_depth if tracker else 0
            )

            return {
                "result": result,
                "execution_time_ms": (
                    end_time - start_time
                ) * 1000,
                "memory_current_mb": (
                    current_memory / (1024 * 1024)
                ),
                "memory_peak_mb": (
                    peak_memory / (1024 * 1024)
                ),
                "recursion_depth": recursion_depth
            }

        finally:
            if not tracing_was_active:
                tracemalloc.stop()

    @staticmethod
    def measure_repeated(
        function,
        *args,
        runs=5,
        repeat_below_ms=1000,
        **kwargs
    ):
        """Ukur waktu (median beberapa kali) dan memori secara terpisah.

        tracemalloc memperlambat program, sehingga waktu diukur TANPA
        tracemalloc. Memori (peak) dan kedalaman rekursi diukur pada satu
        jalan terpisah dengan tracemalloc.

        Hasil algoritma (result) diambil dari jalan pengukur waktu, bukan
        dari jalan tracemalloc, karena tracemalloc dapat membuat algoritma
        yang dibatasi waktu berhenti lebih awal.

        Jika jalan pertama lebih lambat dari repeat_below_ms, tidak
        diulang (menghindari pengujian yang terlalu lama).
        """
        times = []
        result = None

        for index in range(runs):
            gc.collect()

            start_time = time.perf_counter()
            result = function(*args, **kwargs)
            elapsed_ms = (time.perf_counter() - start_time) * 1000

            times.append(elapsed_ms)

            if index == 0 and elapsed_ms > repeat_below_ms:
                break

        memory_run = PerformanceMonitor.measure(function, *args, **kwargs)

        return {
            "result": result,
            "runs": len(times),
            "time_median_ms": statistics.median(times),
            "time_min_ms": min(times),
            "time_max_ms": max(times),
            "memory_peak_mb": memory_run["memory_peak_mb"],
            "recursion_depth": memory_run["recursion_depth"],
        }
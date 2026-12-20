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
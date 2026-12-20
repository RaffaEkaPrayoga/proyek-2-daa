
import time
import tracemalloc


class PerformanceMonitor:

    @staticmethod
    def measure(function, *args, **kwargs):
        # Mulai pengukuran memori
        tracing_was_active = tracemalloc.is_tracing()

        if not tracing_was_active:
            tracemalloc.start()

        try:
            # Mulai pengukuran waktu
            start_time = time.perf_counter()

            result = function(*args, **kwargs)

            end_time = time.perf_counter()

            # Ambil informasi penggunaan memori
            current_memory, peak_memory = tracemalloc.get_traced_memory()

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
                )
            }

        finally:
            if not tracing_was_active:
                tracemalloc.stop()

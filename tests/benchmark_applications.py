"""Disposable, in-process Django workload; no production load claims."""
import argparse
import json
import math
import os
from pathlib import Path
import platform
import statistics
import subprocess
import sys
import tempfile
import time


def summarize(values):
    ordered = sorted(values)
    return {"n": len(values), "median_ms": statistics.median(values),
            "p95_ms": ordered[math.ceil(.95 * len(values)) - 1],
            "p99_ms": ordered[math.ceil(.99 * len(values)) - 1]}


def worker():
    started = time.perf_counter()
    import did_djcore  # noqa: F401
    imported = time.perf_counter()
    from did_djcore.settings.builder import build_settings
    build_settings()
    built = time.perf_counter()
    import django
    django.setup()
    ready = time.perf_counter()
    from django.core.management import call_command
    from django.contrib.auth import get_user_model
    from django.db import connection
    from django.test import Client
    from django.test.utils import CaptureQueriesContext
    from did_djcore.auth.services import authenticate_user, register_user, change_password
    call_command("migrate", verbosity=0, interactive=False)
    user = get_user_model().objects.create_user(email="benchmark@example.com", password="Benchmark-only-password-784!", is_active=True)
    result = {"import_ms": (imported-started)*1000, "build_ms": (built-imported)*1000,
              "django_setup_ms": (ready-built)*1000, "django": django.get_version(),
              "hasher": user.password.split("$",1)[0], "workloads": {}}
    def measure(name, operation, n=20):
        for _ in range(2):
            operation()
        samples = []
        for _ in range(n):
            start = time.perf_counter()
            operation()
            samples.append((time.perf_counter()-start)*1000)
        with CaptureQueriesContext(connection) as queries:
            operation()
        result["workloads"][name] = {**summarize(samples), "sql_count": len(queries),
            "sql_writes": sum(q["sql"].lstrip().split()[0].upper() in {"UPDATE","INSERT","DELETE"} for q in queries),
            "serial_ops_per_s": 1000 / statistics.mean(samples)}
    client = Client(enforce_csrf_checks=True)
    def get(client, path):
        response = client.get(path, secure=True)
        assert response.status_code == 200, (path, response.status_code)
    measure("anonymous_probe", lambda: get(client,"/probe/"))
    client.force_login(user)
    measure("session_probe", lambda: get(client,"/probe/"))
    def login(success):
        found = authenticate_user(None,user.email,"Benchmark-only-password-784!" if success else "Wrong-password-784!")
        assert bool(found) == success
    measure("login_service_success", lambda: login(True), 5)
    measure("login_service_failure", lambda: login(False), 5)
    counter = iter(range(1000))
    measure("registration_service", lambda: register_user(request=None,email=f"bench{next(counter)}@example.com",password="Benchmark-only-password-784!", first_name="Benchmark",last_name="User"), 5)
    measure("password_change_service", lambda: change_password(request=None,user=user,password="Benchmark-only-password-784!"),5)
    from django.contrib.auth.tokens import default_token_generator
    from django.utils.http import urlsafe_base64_encode
    from django.utils.encoding import force_bytes
    from did_djcore.auth.services import confirm_password_reset, complete_initial_password_setup
    from did_djcore.auth.tokens import make_initial_password_token
    from did_djcore.models import PendingActivation
    def reset():
        user.refresh_from_db()
        assert confirm_password_reset(request=None,uidb64=urlsafe_base64_encode(force_bytes(user.pk)),
            token=default_token_generator.make_token(user),password="Benchmark-only-password-784!")
    def setup():
        account=get_user_model().objects.create_user(email=f"setup{next(counter)}@example.com",password=None,is_active=False)
        PendingActivation.objects.create(user=account,requires_password_setup=True)
        uid, token=make_initial_password_token(account)
        assert complete_initial_password_setup(request=None,uidb64=uid,token=token,password="Benchmark-only-password-784!")
    measure("reset_with_token_generation",reset,5)
    measure("setup_with_account_provisioning",setup,5)
    from concurrent.futures import ThreadPoolExecutor
    def anonymous(_):
        try:
            get(Client(enforce_csrf_checks=True),"/probe/")
        finally:
            from django.db import connections
            connections.close_all()
    start=time.perf_counter()
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(anonymous,range(80)))
    result["anonymous_4_threads_ops_per_s"]=80/(time.perf_counter()-start)
    if os.environ["DJCORE_BENCH_MODE"] != "session":
        from rest_framework.test import APIClient
        from rest_framework_simplejwt.tokens import RefreshToken
        from did_djcore.auth.api_keys import create_api_key
        user.refresh_from_db()
        refresh = RefreshToken.for_user(user)
        api = APIClient()
        api.credentials(HTTP_AUTHORIZATION="Bearer " + str(refresh.access_token))
        measure("jwt_profile",lambda:get(api,"/api/auth/profile/"))
        _, key = create_api_key(user=user,name="benchmark",scopes=["profile"])
        api.credentials(HTTP_AUTHORIZATION="ApiKey " + key)
        measure("api_key_scoped_probe",lambda:get(api,"/key-probe/"))
        api.credentials()
        def renew():
            token = RefreshToken.for_user(user)
            response = api.post("/api/auth/refresh/", {"refresh":str(token)},secure=True)
            assert response.status_code == 200, response.status_code
        measure("jwt_issue_and_refresh",renew,5)
        if os.environ["DJCORE_BENCH_MODE"] == "hybrid":
            api.force_login(user)
            measure("hybrid_session_probe",lambda:get(api,"/key-probe/"))
    result["loaded_optional"] = {name: name in sys.modules for name in ["rest_framework","rest_framework_simplejwt","django_redis"]}
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes
        class Counters(ctypes.Structure):
            _fields_ = [("cb",wintypes.DWORD),("faults",wintypes.DWORD)] + [(name,ctypes.c_size_t) for name in ["peak","working","a","b","c","d","e","f"]]
        counters= Counters()
        counters.cb=ctypes.sizeof(counters)
        kernel=ctypes.windll.kernel32
        kernel.GetCurrentProcess.restype=wintypes.HANDLE
        ctypes.windll.psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
        if ctypes.windll.psapi.GetProcessMemoryInfo(kernel.GetCurrentProcess(),ctypes.byref(counters),counters.cb):
            result["worker_working_set_bytes"]=counters.working
            result["worker_peak_working_set_bytes"]=counters.peak
    print("BENCH_RESULT="+json.dumps(result))


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--worker",action="store_true")
    parser.add_argument("--output",default=".qa-artifacts-phase6/applications.json")
    parser.add_argument("--repetitions",type=int,default=3)
    args=parser.parse_args()
    if args.worker:
        worker()
        return
    if not 1 <= args.repetitions <= 10:
        parser.error("repetitions must be 1..10")
    results={"python":platform.python_version(),"os":platform.platform(),"cpu":platform.processor(),
             "logical_cpus":os.cpu_count(),"warmup":2,"concurrency":1,"runs":[]}
    for profile in ("dev","prod"):
        if profile=="prod" and not os.getenv("DID_DJCORE_REDIS_URL"):
            results["production_skipped"]="Dedicated DID_DJCORE_REDIS_URL unavailable"
            continue
        for mode in ("session","api","hybrid"):
            for repetition in range(args.repetitions):
                with tempfile.TemporaryDirectory(prefix="djcore-benchmark-") as temporary:
                    root=Path(temporary)
                    (root/"benchmark-owned").touch()
                    (root/"staticfiles").mkdir()
                    environment={k:v for k,v in os.environ.items() if not k.startswith(("CORE_","DB_","DATABASE_","AUTH_","API_","DJANGO_","EMAIL_"))}
                    environment.update({"DJANGO_SETTINGS_MODULE":"tests.performance_settings","DJCORE_BENCH_ROOT":temporary,
                        "DJCORE_BENCH_MODE":mode,"DJANGO_BASE_DIR":temporary,"DJANGO_ENV":profile,
                        "SECRET_KEY":"synthetic-benchmark-only-not-a-deployment-secret-0123456789abcdef",
                        "DB_ENGINE":"django.db.backends.postgresql","DB_NAME":"unused_benchmark_configuration",
                        "ALLOWED_HOSTS":"testserver,localhost", "CORE_PUBLIC_ORIGIN":"https://testserver",
                        "CORE_ENABLE_API":str(mode!="session"),"CORE_ENABLE_API_KEYS":str(mode!="session"),"CORE_ENABLE_REDIS":str(profile=="prod"),
                        "CORE_REDIS_REQUIRED":str(profile=="prod"),"REDIS_URL":os.getenv("DID_DJCORE_REDIS_URL","redis://127.0.0.1:16392/0"),
                        "REDIS_KEY_PREFIX":f"benchmark-{root.name}","EMAIL_BACKEND":"django.core.mail.backends.locmem.EmailBackend"})
                    process=subprocess.run([sys.executable,"-m","tests.benchmark_applications","--worker"],env=environment,capture_output=True,text=True,timeout=180)
                    if process.returncode:
                        raise RuntimeError(process.stderr[-5000:])
                    row=json.loads(next(line.removeprefix("BENCH_RESULT=") for line in process.stdout.splitlines() if line.startswith("BENCH_RESULT=")))
                    results["runs"].append({"profile":profile,"mode":mode,"repetition":repetition,**row})
                    destination=Path(args.output)
                    destination.parent.mkdir(parents=True,exist_ok=True)
                    destination.write_text(json.dumps(results,indent=2),encoding="utf-8")
                    print(profile,mode,repetition,"complete",flush=True)


if __name__ == "__main__":
    main()

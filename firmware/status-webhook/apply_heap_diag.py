#!/usr/bin/env python3
"""Stage heap measurements without extra dynamic measurement allocation."""
from pathlib import Path
import shutil
import sys
root=Path(sys.argv[1])
overlay=Path(__file__).resolve().parent
shutil.copyfile(overlay/"lilygo_heap_diag.h",root/"main/lilygo_heap_diag.h")
def edit(path,old,new):
    p=root/path
    s=p.read_text()
    if s.count(old)!=1:
        raise SystemExit(f"heap anchor {path}: {s.count(old)} {old[:90]!r}")
    p.write_text(s.replace(old,new,1))
edit("main/autopid.c",'#include "kangoo_lbc.h"','#include "kangoo_lbc.h"\n#include "lilygo_heap_diag.h"')
edit("main/autopid.c","    all_pids = load_all_pids();","    lilygo_heap_sample(LILYGO_HEAP_PROFILE_BEGIN);\n    all_pids = load_all_pids();\n    lilygo_heap_sample(LILYGO_HEAP_PROFILE_END);")
edit("main/autopid.c",'''    char* buffer = malloc(fsize + 1);
    fread(buffer, fsize, 1, f);
    buffer[fsize] = 0;

    cJSON* root = cJSON_Parse(buffer);
    free(buffer);''','''    if (fsize <= 0) return NULL;
    char* buffer = malloc((size_t)fsize + 1);
    if (!buffer) return NULL;
    if (fread(buffer, 1, (size_t)fsize, f) != (size_t)fsize) {
        free(buffer);
        return NULL;
    }
    buffer[fsize] = 0;
    lilygo_heap_sample(LILYGO_HEAP_PROFILE_BUFFER);
    cJSON* root = cJSON_Parse(buffer);
    lilygo_heap_sample(LILYGO_HEAP_PROFILE_PARSED);
    free(buffer);''')
# Separate privacy filtering from diagnostic selection. Both status paths
# remain redacted; only the direct HTTP read includes the larger diagnostics.
edit("main/config_server.c", "static esp_err_t check_status_handler(httpd_req_t *req)",
     "static char *lilygo_status_json(bool remove_sensitive_info, bool extended);\nstatic esp_err_t check_status_handler(httpd_req_t *req)")
edit("main/config_server.c", "char *resp_str = config_server_get_status_json(true);",
     "char *resp_str = lilygo_status_json(true, true);")
edit("main/config_server.c", "char *config_server_get_status_json(bool remove_sensitive_info)\n{",
     """char *config_server_get_status_json(bool remove_sensitive_info)
{
    return lilygo_status_json(remove_sensitive_info, false);
}
static char *lilygo_status_json(bool remove_sensitive_info, bool extended)
{""")
edit("main/config_server.c",'''    lilygo_lbc_diag_json(root);''','''    if (extended) {
        lilygo_lbc_diag_json(root);
        extern void lilygo_heap_json(cJSON *root);
        lilygo_heap_json(root);
    }''')

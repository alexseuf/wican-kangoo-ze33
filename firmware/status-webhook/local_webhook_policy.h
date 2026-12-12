// SPDX-License-Identifier: GPL-3.0-only
#pragma once
#include <stdbool.h>
#include <string.h>
#include <stdio.h>

// Only a manually configured RFC1918 IPv4 HTTP HA webhook is preferred.
// Do not derive a local URL from a remote URL or change webhook identity.
static inline const char *ha_local_webhook_path(const char *url)
{
    if (!url || strncmp(url, "http://", 7) != 0) return NULL;
    const char *host = url + 7;
    if (*host < '0' || *host > '9') return NULL;
    unsigned a,b,c,d;
    int n = 0;
    if (sscanf(host,"%3u.%3u.%3u.%3u%n",&a,&b,&c,&d,&n) != 4 ||
        n <= 0 || a>255 || b>255 || c>255 || d>255) return NULL;
    if (strspn(host,"0123456789.") != (size_t)n) return NULL;
    if (!(a==10 || (a==172 && b>=16 && b<=31) || (a==192 && b==168))) return NULL;
    const char *path = host+n;
    if (*path==':') {
        unsigned port=0;
        ++path;
        if (*path<'0' || *path>'9') return NULL;
        while (*path>='0' && *path<='9') {
            port=port*10+(*path++-'0');
            if (port>65535) return NULL;
        }
        if (!port) return NULL;
    }
    const char prefix[]="/api/webhook/";
    if (strncmp(path,prefix,sizeof(prefix)-1)!=0) return NULL;
    const char *token=path+sizeof(prefix)-1;
    if (!*token || token[strspn(token,"abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-")]) return NULL;
    return path;
}

static inline bool ha_preserve_local_url(const char *old_url, const char *new_url, bool replace)
{
    if (replace || !new_url || strncmp(new_url,"https://",8)!=0) return false;
    const char *old_path=ha_local_webhook_path(old_url);
    const char *authority=new_url+8;
    const char *new_path=strchr(authority,'/');
    if (!old_path || !new_path || new_path==authority) return false;
    // Never preserve on ambiguous URL authority.
    for (const char *p=authority; p<new_path; ++p)
        if (*p=='@' || *p=='?' || *p=='#' || *p=='\\' || *p<=32) return false;
    return strcmp(old_path,new_path)==0;
}

#include <assert.h>
#include "lilygo_runtime_policy.h"
int main(void) {
    int64_t t=1000000;
    assert(lilygo_session_valid(t,t,0,false));
    assert(lilygo_session_valid(t+LILYGO_REPLY_GRACE_US-1,t,0,false));
    assert(!lilygo_session_valid(t+LILYGO_REPLY_GRACE_US,t,0,false));
    assert(lilygo_session_valid(t+LILYGO_SESSION_US-1,t,t+LILYGO_SESSION_US-1000000,false));
    assert(!lilygo_session_valid(t+LILYGO_SESSION_US,t,t+LILYGO_SESSION_US-1,false));
    assert(!lilygo_session_valid(t+1,t,t,true));
    assert(!lilygo_session_valid(t-1,t,0,false));
    assert(!lilygo_session_valid(t+1,t,t+2,false));
    return 0;
}

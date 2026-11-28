#ifndef TGC_H
#define TGC_H
#include <stddef.h>
#ifdef __cplusplus
extern "C" {
#endif
/* Obtain bounded, NUL-terminated JSON from the manager. Caller frees *json.
 * Returns 0 on success, -1 on error (errno set). No shell is executed.
 * Parse and validate schema_version=1 using the application's JSON parser. */
int tgc_resolve(const char *app_id, char **json, size_t *length);
#ifdef __cplusplus
}
#endif
#endif

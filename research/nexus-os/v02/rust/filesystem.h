#ifndef NEXUS_FILESYSTEM_H
#define NEXUS_FILESYSTEM_H
#include <stdint.h>
/* The kernel must provide these verified dedicated disk callbacks.
 * Return 1 on completed operation, 0 on error. Exact 512-byte buffers. */
int nx_fs_read_sector(uint32_t lba,uint8_t *sector);
int nx_fs_write_sector(uint32_t lba,const uint8_t *sector);
int nx_fs_flush(void);

#define NXFS_FIRST_LBA 3u
#define NXFS_LAST_LBA 36u
#define NXFS_MAX_FILES 8u
#define NXFS_MAX_NAME 31u
#define NXFS_MAX_DATA 960u

#define NXFS_OK 1
#define NXFS_INVALID (-1)
#define NXFS_UNFORMATTED (-2)
#define NXFS_CORRUPT (-3)
#define NXFS_IO (-4)
#define NXFS_NOT_FOUND (-5)
#define NXFS_EXISTS (-6)
#define NXFS_FULL (-7)
#define NXFS_BUFFER (-8)
#define NXFS_NOT_MOUNTED (-9)
#define NXFS_BUSY (-10)
#define NXFS_GENERATION_EXHAUSTED (-11)

/* All paths are explicit-length ASCII absolute flat paths, no NUL.
 * The trusted kernel must validate pointed-to memory and ranges prior to calls.
 * Read/list return raw bytes written, or negative status. No NUL terminator. */
int nxfs_mount(void);
int nxfs_format(void);
int nxfs_create(const uint8_t *path,uint32_t path_len);
int nxfs_write(const uint8_t *path,uint32_t path_len,const uint8_t *data,uint32_t data_len);
int nxfs_read(const uint8_t *path,uint32_t path_len,uint8_t *out,uint32_t capacity);
int nxfs_list(uint32_t sorted_index,uint8_t *out,uint32_t capacity);
int nxfs_rename(const uint8_t *path,uint32_t path_len,const uint8_t *new_path,uint32_t new_path_len);
int nxfs_delete(const uint8_t *path,uint32_t path_len);

/* Additive user policy ABI. Raw internal operations remain unchanged. */
#define NXFS_USER_CAPACITY 7u
#define NXFS_STAT_LEN 56u
#define NXFS_EXPORT_MAX 8320u
#define NXFS_STALE (-12)
#define NXFS_RESERVED (-13)
int nxfs_user_create_data(const uint8_t *path,uint32_t path_len,const uint8_t *data,uint32_t data_len);
int nxfs_user_copy(const uint8_t *path,uint32_t path_len,const uint8_t *new_path,uint32_t new_path_len);
int nxfs_user_copy_if(const uint8_t *path,uint32_t path_len,const uint8_t *new_path,uint32_t new_path_len,uint64_t expected_generation,const uint8_t *expected_sha,uint32_t expected_sha_len);
int nxfs_user_stat(const uint8_t *path,uint32_t path_len,uint8_t *out,uint32_t capacity);
int nxfs_user_export(uint8_t *out,uint32_t capacity);
#endif

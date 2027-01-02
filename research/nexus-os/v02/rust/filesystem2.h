#ifndef NEXUS_FILESYSTEM2_H
#define NEXUS_FILESYSTEM2_H
#include <stdint.h>
#define NXFS2_FIRST_LBA 37
#define NXFS2_LAST_LBA 166
#define NXFS2_MAX_ENTRIES 32
#define NXFS2_MAX_PATH 59
#define NXFS2_MAX_DATA 960
#define NXFS2_STAT_LEN 56
#define NXFS2_NOT_DIR (-14)
#define NXFS2_IS_DIR (-15)
#define NXFS2_NOT_EMPTY (-16)
int nx_fs2_read_sector(uint32_t lba,uint8_t*buf);
int nx_fs2_write_sector(uint32_t lba,const uint8_t*buf);
int nx_fs2_flush(void);
int nxfs2_mount(void);
int nxfs2_format(void);
int nxfs2_mkdir(const uint8_t *path,uint32_t len);
int nxfs2_create_data(const uint8_t *path,uint32_t len,const uint8_t *data,uint32_t data_len);
int nxfs2_write(const uint8_t *path,uint32_t len,const uint8_t *data,uint32_t data_len);
int nxfs2_write_if(const uint8_t *path,uint32_t len,const uint8_t *data,uint32_t data_len,uint64_t generation,const uint8_t *sha,uint32_t sha_len);
int nxfs2_read(const uint8_t *path,uint32_t len,uint8_t *out,uint32_t capacity);
int nxfs2_rename(const uint8_t *path,uint32_t len,const uint8_t *dst,uint32_t dst_len);
int nxfs2_delete(const uint8_t *path,uint32_t len);
int nxfs2_stat(const uint8_t *path,uint32_t len,uint8_t *out,uint32_t capacity);
int nxfs2_list(const uint8_t *dir,uint32_t len,uint32_t sorted_index,uint8_t *out,uint32_t capacity);
#endif

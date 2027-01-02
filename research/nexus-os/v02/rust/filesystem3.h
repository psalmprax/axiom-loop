#ifndef NEXUS_FILESYSTEM3_H
#define NEXUS_FILESYSTEM3_H
#include <stdint.h>
#define NXFS3_FIRST_LBA 1024u
#define NXFS3_LAST_LBA 33857u
#define NXFS3_MAX_ENTRIES 128u
#define NXFS3_MAX_PATH 80u
#define NXFS3_MAX_FILE 65536u
#define NXFS3_CHUNK 4096u
#define NXFS3_STAT_LEN 56u
#define NXFS3_USAGE_LEN 24u
#define NXFS3_INCOMPLETE (-17)
#define NXFS3_DUPLICATE (-18)
int nx_fs3_read_sector(uint32_t lba,uint8_t*buf);
int nx_fs3_write_sector(uint32_t lba,const uint8_t*buf);
int nx_fs3_flush(void);
int nxfs3_mount(void);
int nxfs3_format(void);
int nxfs3_mkdir(const uint8_t *path,uint32_t len);
int nxfs3_delete(const uint8_t *path,uint32_t len);
int nxfs3_rename(const uint8_t *path,uint32_t len,const uint8_t *dst,uint32_t dst_len);
int nxfs3_stat(const uint8_t *path,uint32_t len,uint8_t *out,uint32_t cap);
int nxfs3_list(const uint8_t *dir,uint32_t len,uint32_t index,uint8_t *out,uint32_t cap);
int nxfs3_usage(uint8_t*out,uint32_t cap);
int nxfs3_create_data(const uint8_t *path,uint32_t len,const uint8_t*data,uint32_t data_len);
int nxfs3_write_data(const uint8_t *path,uint32_t len,const uint8_t*data,uint32_t data_len,uint64_t generation);
int nxfs3_read_chunk(const uint8_t *path,uint32_t len,uint32_t offset,uint8_t*out,uint32_t cap,uint64_t generation);
int nxfs3_stage_begin(const uint8_t *path,uint32_t len,uint32_t size,uint32_t replace,uint64_t generation,uint64_t*token_out);
int nxfs3_stage_write(uint64_t token,uint32_t offset,const uint8_t*data,uint32_t len);
int nxfs3_stage_commit(uint64_t token);
int nxfs3_stage_abort(uint64_t token);
#endif

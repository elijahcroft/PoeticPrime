/* Stand-ins for the few Microsoft runtime symbols that gwnum64.lib expects but MinGW does not provide. */
#include <stdio.h>
#include <stdlib.h>
#include <stdarg.h>
#include <stdint.h>
uintptr_t __security_cookie = 0x2B992DDFA232ULL;
void __security_check_cookie(uintptr_t c){ if (c != __security_cookie) abort(); }
int __GSHandlerCheck(void*a,void*b,void*c,void*d){ (void)a;(void)b;(void)c;(void)d; return 1; }
void __report_rangecheckfailure(void){ abort(); }
int __stdio_common_vsprintf(unsigned long long o,char*b,size_t n,const char*f,void*l,va_list a){ (void)o;(void)l; if (n > 0x7fffffff) n = 0x7fffffff; return __mingw_vsnprintf(b,n,f,a); }
int __stdio_common_vsscanf(unsigned long long o,const char*b,size_t n,const char*f,void*l,va_list a){ (void)o;(void)n;(void)l; return __mingw_vsscanf(b,f,a); }
__asm__(".globl __chkstk\n__chkstk:\n jmp ___chkstk_ms\n");
int _fltused = 0x9875;

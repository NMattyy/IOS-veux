/*
 * veuxgputest: one command buffer from a program through VeuxGPU (iokit/Kernel/arm/VeuxGPU.cpp).
 * Opens the service, reads the GPU's parameters, makes a 16 KiB buffer, writes into it a
 * command buffer of one CP_MEM_WRITE (a known word to +0x800 of the same buffer), submits it,
 * waits for it and reads the word back. Prints each step; exit code 0 when the GPU wrote it.
 * tools/veux-root-tweaks.py --gputest runs it once at boot with its output on /dev/console,
 * which the kernel log on disk keeps.
 */
#include <stdio.h>
#include <stdint.h>
#include <unistd.h>
#include <IOKit/IOKitLib.h>

static uint32_t
pkt7(uint32_t op, uint32_t cnt)
{
#define ODD(v) ((0x9669u >> (0xfu & ((v) ^ ((v) >> 4) ^ ((v) >> 8) ^ ((v) >> 12) ^ ((v) >> 16) ^ \
	((v) >> 20) ^ ((v) >> 24) ^ ((v) >> 28)))) & 1u)
	return (7u << 28) | (cnt & 0x7fffu) | (ODD(cnt) << 15) | ((op & 0x7fu) << 16) | (ODD(op) << 23);
}

int
main(void)
{
	io_service_t svc = IOServiceGetMatchingService(kIOMainPortDefault, IOServiceMatching("VeuxGPU"));
	if (!svc) {
		printf("veuxgputest: no VeuxGPU service\n");
		return 1;
	}
	io_connect_t c;
	kern_return_t kr = IOServiceOpen(svc, mach_task_self(), 0, &c);
	printf("veuxgputest: open %#x\n", kr);
	if (kr) {
		return 1;
	}
	/* Started by launchd at boot: the kernel keeps the ring only after its own GPU tests,
	 * a minute or two after boot. Ask until the GPU answers (kIOReturnNotReady before). */
	for (int t = 0; t < 60; t++) {
		uint64_t p = 1, v = 0;
		uint32_t n = 1;
		kr = IOConnectCallScalarMethod(c, 0, &p, 1, &v, &n);
		if (kr != kIOReturnNotReady) {
			break;
		}
		sleep(5);
	}
	printf("veuxgputest: GPU %s (%#x)\n", kr ? "not ready" : "ready", kr);
	if (kr) {
		return 1;
	}
	for (uint64_t p = 1; p <= 6; p++) {
		uint64_t v = 0;
		uint32_t n = 1;
		kr = IOConnectCallScalarMethod(c, 0, &p, 1, &v, &n);
		printf("veuxgputest: param %llu = %#llx (%#x)\n", p, v, kr);
	}
	uint64_t size = 0x4000, out[2] = {0};
	uint32_t n = 2;
	kr = IOConnectCallScalarMethod(c, 1, &size, 1, out, &n);
	printf("veuxgputest: new buffer %#x handle %llu gpu %#llx\n", kr, out[0], out[1]);
	if (kr) {
		return 1;
	}
	mach_vm_address_t va = 0;
	mach_vm_size_t len = 0;
	kr = IOConnectMapMemory64(c, (uint32_t)out[0], mach_task_self(), &va, &len, kIOMapAnywhere);
	printf("veuxgputest: map %#x at %#llx size %#llx\n", kr, va, len);
	if (kr) {
		return 1;
	}
	volatile uint32_t *b = (volatile uint32_t *)va;
	uint64_t dst = out[1] + 0x800;
	b[0] = pkt7(0x3d, 3);	/* CP_MEM_WRITE */
	b[1] = (uint32_t)dst;
	b[2] = (uint32_t)(dst >> 32);
	b[3] = 0xc0ffee04u;
	b[0x200] = 0;
	__asm__ volatile("dsb sy" ::: "memory");
	uint64_t sub[3] = {1, out[1], 4}, seq = 0;
	n = 1;
	kr = IOConnectCallScalarMethod(c, 3, sub, 3, &seq, &n);
	printf("veuxgputest: submit %#x submission %llu\n", kr, seq);
	if (kr) {
		return 1;
	}
	uint64_t w[2] = {seq, 1000};
	kr = IOConnectCallScalarMethod(c, 4, w, 2, NULL, NULL);
	uint32_t got = b[0x200];
	printf("veuxgputest: wait %#x word %#x (%s)\n", kr, got, got == 0xc0ffee04u ? "GPU wrote memory" : "not written");
	return got == 0xc0ffee04u ? 0 : 1;
}

/* Relocatable host storage. Keep aliases at the same address. */
SECTIONS {
  .bss.bfdata (NOLOAD) : ALIGN(64) {
    bf_state = .;
    . += 65536;
    bf_environment = .;
    environ = .;
    __environ = .;
    . += 8;
  }
}

class K {
  val raw = """a "quoted" // not comment
  @Scheduled(cron = "59 0 * * * *")
  """
  @Scheduled(cron = "1 0 * * * *") fun a() {}
  val s = "http://x/y"; @Scheduled(cron = "2 0 * * * *") fun b() {}
  val t = "${'$'}{x} \"q\""; @Scheduled(cron = "3 0 * * * *") fun c() {}
  val ch = '"'; @Scheduled(cron = "4 0 * * * *") fun d() {}
  /* nested /* inner */ still comment @Scheduled(cron = "59 1 * * * *") */
  @Scheduled(cron = "5 0 * * * *") fun e() {}
  val tpl = "a ${ "b" } c"; @Scheduled(cron = "6 0 * * * *") fun f() {}
}

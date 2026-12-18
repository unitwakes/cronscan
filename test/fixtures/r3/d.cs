class C {
  string v = @"C:\dir\" ; [TimerTrigger("0 1 * * * *")] void a() {}
  string w = @"say ""hi"" // x"; [TimerTrigger("0 2 * * * *")] void b() {}
  string i = $"{x} // y"; [TimerTrigger("0 3 * * * *")] void c() {}
  string r = """raw "quoted" // z"""; [TimerTrigger("0 4 * * * *")] void d() {}
  char c1 = '"'; [TimerTrigger("0 5 * * * *")] void e() {}
  string vi = $@"{x} ""q"" // w"; [TimerTrigger("0 6 * * * *")] void f() {}
  /// <summary>doc's</summary>
  [TimerTrigger("0 7 * * * *")] void g() {}
  // [TimerTrigger("0 59 * * * *")]
}

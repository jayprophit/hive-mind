// Uno companion protocol: HM1:OK lights the indicator; everything else fails off.
bool healthy(const char *frame) {
  return frame && strcmp(frame, "HM1:OK") == 0;
}
void setup() {
  pinMode(LED_BUILTIN, OUTPUT);
  digitalWrite(LED_BUILTIN, LOW);
  Serial.begin(9600);
  if (healthy("HM1:OK") && !healthy("HM1:FAIL") && !healthy("HM1:OK?") && !healthy("")) {
    Serial.println("HIVE_UNO_SELFTEST_PASS");
  }
}
void loop() {
  static unsigned long last = 0;
  if (Serial.available()) {
    char frame[20];
    size_t n = Serial.readBytesUntil('\n', frame, sizeof(frame)-1);
    frame[n] = 0;
    digitalWrite(LED_BUILTIN, n == 6 && healthy(frame) ? HIGH : LOW);
    last = millis();
  }
  if (millis() - last > 5000) digitalWrite(LED_BUILTIN, LOW);
}

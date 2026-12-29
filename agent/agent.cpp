// Field agent: every reading goes to a local SQLite outbox first and is deleted
// only after the server acknowledges it. The sensor is synthetic.
#include <grpcpp/grpcpp.h>
#include <sqlite3.h>
#include <chrono>
#include <cmath>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <sstream>
#include <stdexcept>
#include <thread>
#include "edge.grpc.pb.h"

static std::string env(const char* k, const std::string& fallback) {
  const char* v = std::getenv(k);
  return v ? v : fallback;
}
static std::string slurp(const std::string& path) {
  std::ifstream f(path);
  if (!f) throw std::runtime_error("cannot read " + path);
  std::stringstream s;
  s << f.rdbuf();
  return s.str();
}

class Db {
 public:
  explicit Db(const std::string& path) {
    if (sqlite3_open(path.c_str(), &db_) != SQLITE_OK) throw std::runtime_error("cannot open " + path);
    exec("PRAGMA journal_mode=WAL");
    exec("CREATE TABLE IF NOT EXISTS outbox(seq INTEGER PRIMARY KEY AUTOINCREMENT,"
         " unix_ms INTEGER NOT NULL, temp_c REAL NOT NULL, volts REAL NOT NULL)");
  }
  ~Db() { sqlite3_close(db_); }
  void exec(const std::string& sql) {
    char* err = nullptr;
    if (sqlite3_exec(db_, sql.c_str(), nullptr, nullptr, &err) != SQLITE_OK) throw std::runtime_error(err);
  }
  void add(int64_t ms, double temp, double volts) {
    sqlite3_stmt* s;
    sqlite3_prepare_v2(db_, "INSERT INTO outbox(unix_ms,temp_c,volts) VALUES(?,?,?)", -1, &s, nullptr);
    sqlite3_bind_int64(s, 1, ms);
    sqlite3_bind_double(s, 2, temp);
    sqlite3_bind_double(s, 3, volts);
    int rc = sqlite3_step(s);
    sqlite3_finalize(s);
    if (rc != SQLITE_DONE) throw std::runtime_error("outbox insert failed");
  }
  void fill(edge::v1::Batch& batch, int limit) {
    sqlite3_stmt* s;
    sqlite3_prepare_v2(db_, "SELECT seq,unix_ms,temp_c,volts FROM outbox ORDER BY seq LIMIT ?", -1, &s, nullptr);
    sqlite3_bind_int(s, 1, limit);
    while (sqlite3_step(s) == SQLITE_ROW) {
      auto* r = batch.add_readings();
      r->set_seq(sqlite3_column_int64(s, 0));
      r->set_unix_ms(sqlite3_column_int64(s, 1));
      r->set_temp_c(sqlite3_column_double(s, 2));
      r->set_volts(sqlite3_column_double(s, 3));
    }
    sqlite3_finalize(s);
  }

 private:
  sqlite3* db_ = nullptr;
};

int main() {
  const std::string device = env("DEVICE_ID", "station-1"), certs = env("CERT_DIR", "/certs");
  Db db(env("OUTBOX", "/data/outbox.db"));
  grpc::SslCredentialsOptions tls;
  tls.pem_root_certs = slurp(certs + "/ca.crt");
  tls.pem_cert_chain = slurp(certs + "/" + device + ".crt");
  tls.pem_private_key = slurp(certs + "/" + device + ".key");
  auto stub = edge::v1::Ingest::NewStub(grpc::CreateChannel(env("SERVER", "server:50051"), grpc::SslCredentials(tls)));

  for (long tick = 0;; ++tick) {
    auto ms = std::chrono::duration_cast<std::chrono::milliseconds>(std::chrono::system_clock::now().time_since_epoch()).count();
    // one over-temperature spike every 30 ticks so the alert path has something to do
    double temp = tick % 30 == 29 ? 92.0 : 45.0 + 5.0 * std::sin(tick / 7.0);
    db.add(ms, temp, 12.0 + 0.1 * std::cos(tick / 5.0));

    edge::v1::Batch batch;
    batch.set_device_id(device);
    db.fill(batch, 200);
    grpc::ClientContext ctx;
    ctx.set_deadline(std::chrono::system_clock::now() + std::chrono::seconds(2));
    edge::v1::Ack ack;
    auto status = stub->Send(&ctx, batch, &ack);
    if (status.ok()) db.exec("DELETE FROM outbox WHERE seq <= " + std::to_string(ack.last_seq()));
    else std::cerr << "send failed, keeping " << batch.readings_size() << " readings: " << status.error_message() << std::endl;
    std::this_thread::sleep_for(std::chrono::milliseconds(std::stoi(env("INTERVAL_MS", "500"))));
  }
}

using System;
using System.IO;
using System.Net.Http;
using System.Net.Http.Headers;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Threading;
using System.Threading.Tasks;
using System.Windows.Forms;

namespace UAVComply.MissionPlannerPlugin
{
    public sealed class UAVComplyConfig
    {
        public string BaseUrl { get; set; } = "https://www.uavcomply.com";
        public string ApiKey { get; set; } = "";
        public string AircraftId { get; set; } = "";
        public string CorridorId { get; set; } = "";
        public string LogDirectory { get; set; } = "";
        public bool EnforcePreArmGate { get; set; } = true;
        public bool AutoUploadOnDisarm { get; set; } = true;
    }

    public sealed class DispatchGateResponse
    {
        public bool Ok { get; set; }
        public string Decision { get; set; } = "NO_GO";
        public int HttpStatus { get; set; }
        public string[]? Blockers { get; set; }
    }

    /// <summary>
    /// Open-source MIT Mission Planner integration for UAVComply.
    /// Wire Init(), Exit(), and Loop() into MissionPlanner.Plugin.Plugin when compiled against MissionPlanner assemblies.
    /// </summary>
    public class UAVComplyPlugin
    {
        private static readonly HttpClient Http = new HttpClient
        {
            Timeout = TimeSpan.FromSeconds(45),
        };

        private UAVComplyConfig _config = new UAVComplyConfig();
        private string _configPath = "";
        private bool _lastArmedState;

        public string Name => "UAVComply Compliance & Telemetry Sync";
        public string Version => "1.0.0";
        public string Author => "UAVComply (MIT)";

        public bool Init()
        {
            var appData = Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData);
            var dir = Path.Combine(appData, "UAVComply");
            Directory.CreateDirectory(dir);
            _configPath = Path.Combine(dir, "mission-planner-plugin.json");
            _config = LoadConfig(_configPath);
            return true;
        }

        public bool Exit() => true;

        public async Task<bool> CheckPreArmDispatchGateAsync(CancellationToken ct = default)
        {
            if (string.IsNullOrWhiteSpace(_config.ApiKey) || string.IsNullOrWhiteSpace(_config.AircraftId))
            {
                return true;
            }

            var endpoint = $"{_config.BaseUrl.TrimEnd('/')}/api/v1/dispatch/check";
            var payload = JsonSerializer.Serialize(new
            {
                aircraftId = _config.AircraftId.Trim(),
                corridorId = string.IsNullOrWhiteSpace(_config.CorridorId) ? null : _config.CorridorId.Trim(),
                lockedHttpCode = true,
            });

            using var req = new HttpRequestMessage(HttpMethod.Post, endpoint);
            req.Headers.Authorization = new AuthenticationHeaderValue("Bearer", _config.ApiKey.Trim());
            req.Content = new StringContent(payload, Encoding.UTF8, "application/json");

            using var res = await Http.SendAsync(req, ct).ConfigureAwait(false);
            var body = await res.Content.ReadAsStringAsync().ConfigureAwait(false);

            if ((int)res.StatusCode == 423 || !res.IsSuccessStatusCode)
            {
                MessageBox.Show(
                    $"UAVComply Dispatch Gate blocked arming ({(int)res.StatusCode}).\n\n{body}",
                    "UAVComply Pre-Arm Hold",
                    MessageBoxButtons.OK,
                    MessageBoxIcon.Warning
                );
                return false;
            }

            return true;
        }

        public async Task OnArmStateChangedAsync(bool isArmed, CancellationToken ct = default)
        {
            if (_lastArmedState && !isArmed && _config.AutoUploadOnDisarm)
            {
                await UploadLatestLogAsync(ct).ConfigureAwait(false);
            }
            _lastArmedState = isArmed;
        }

        public async Task<string?> UploadLatestLogAsync(CancellationToken ct = default)
        {
            if (string.IsNullOrWhiteSpace(_config.ApiKey) || string.IsNullOrWhiteSpace(_config.LogDirectory))
            {
                return null;
            }
            if (!Directory.Exists(_config.LogDirectory))
            {
                return null;
            }

            FileInfo? latest = null;
            foreach (var file in new DirectoryInfo(_config.LogDirectory).GetFiles("*.bin"))
            {
                if (latest == null || file.LastWriteTimeUtc > latest.LastWriteTimeUtc)
                {
                    latest = file;
                }
            }
            if (latest == null) return null;

            return await UploadTelemetryFileAsync(latest.FullName, ct).ConfigureAwait(false);
        }

        public async Task<string> UploadTelemetryFileAsync(string filePath, CancellationToken ct = default)
        {
            var endpoint = $"{_config.BaseUrl.TrimEnd('/')}/api/v1/telemetry/ingest";
            var bytes = File.ReadAllBytes(filePath);
            using var sha = SHA256.Create();
            var hashHex = BitConverter.ToString(sha.ComputeHash(bytes)).Replace("-", "").ToLowerInvariant();

            using var form = new MultipartFormDataContent();
            var fileContent = new ByteArrayContent(bytes);
            fileContent.Headers.ContentType = new MediaTypeHeaderValue("application/octet-stream");
            form.Add(fileContent, "file", Path.GetFileName(filePath));
            form.Add(new StringContent("mission_planner_csharp"), "source");
            form.Add(new StringContent(hashHex), "sha256");
            if (!string.IsNullOrWhiteSpace(_config.AircraftId))
            {
                form.Add(new StringContent(_config.AircraftId.Trim()), "aircraftId");
            }

            using var req = new HttpRequestMessage(HttpMethod.Post, endpoint);
            req.Headers.Authorization = new AuthenticationHeaderValue("Bearer", _config.ApiKey.Trim());
            req.Content = form;

            using var res = await Http.SendAsync(req, ct).ConfigureAwait(false);
            return await res.Content.ReadAsStringAsync().ConfigureAwait(false);
        }

        public void SaveConfig(UAVComplyConfig next)
        {
            _config = next;
            var json = JsonSerializer.Serialize(next, new JsonSerializerOptions { WriteIndented = true });
            File.WriteAllText(_configPath, json, Encoding.UTF8);
        }

        private static UAVComplyConfig LoadConfig(string path)
        {
            if (!File.Exists(path)) return new UAVComplyConfig();
            try
            {
                var json = File.ReadAllText(path, Encoding.UTF8);
                return JsonSerializer.Deserialize<UAVComplyConfig>(json) ?? new UAVComplyConfig();
            }
            catch
            {
                return new UAVComplyConfig();
            }
        }
    }
}

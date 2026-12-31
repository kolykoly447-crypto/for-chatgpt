using System.Diagnostics;
using System.IO.Compression;
using System.Text.Json;

namespace RobloxClientPluginManager;

internal static class Program
{
    [STAThread]
    static void Main()
    {
        ApplicationConfiguration.Initialize();
        Application.Run(new MainForm());
    }
}

public sealed class PluginInfo
{
    public string Name { get; set; } = "Unnamed plugin";
    public string Version { get; set; } = "1.0";
    public string Description { get; set; } = "";
    public string EntryPoint { get; set; } = "";
    public bool Enabled { get; set; }
}

public sealed class MainForm : Form
{
    private readonly string pluginRoot = Path.Combine(
        Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
        "RobloxClientPluginManager", "Plugins");
    private readonly ListBox pluginList = new() { Dock = DockStyle.Fill };
    private readonly TextBox details = new() { Dock = DockStyle.Fill, Multiline = true, ReadOnly = true, ScrollBars = ScrollBars.Vertical };
    private readonly Label status = new() { Dock = DockStyle.Bottom, Height = 28, TextAlign = ContentAlignment.MiddleLeft };
    private readonly List<PluginInfo> plugins = new();

    public MainForm()
    {
        Text = "Roblox Client Plugin Manager — External";
        Width = 900;
        Height = 580;
        MinimumSize = new Size(720, 440);
        StartPosition = FormStartPosition.CenterScreen;
        Directory.CreateDirectory(pluginRoot);

        var header = new Label
        {
            Text = "ROBLOX CLIENT PLUGIN MANAGER   /   EXTERNAL PLUGINS",
            Dock = DockStyle.Top,
            Height = 54,
            Padding = new Padding(16, 0, 0, 0),
            TextAlign = ContentAlignment.MiddleLeft,
            Font = new Font("Segoe UI", 13, FontStyle.Bold)
        };

        var buttons = new FlowLayoutPanel
        {
            Dock = DockStyle.Top,
            Height = 48,
            Padding = new Padding(10),
            WrapContents = false
        };
        buttons.Controls.AddRange(new Control[]
        {
            MakeButton("Install ZIP…", (_, _) => InstallZip()),
            MakeButton("Remove", (_, _) => RemoveSelected()),
            MakeButton("Refresh", (_, _) => LoadPlugins()),
            MakeButton("Open plugin folder", (_, _) => OpenFolder()),
            MakeButton("Enable / disable", (_, _) => ToggleSelected())
        });

        var split = new SplitContainer
        {
            Dock = DockStyle.Fill,
            SplitterDistance = 330,
            Padding = new Padding(10)
        };
        split.Panel1.Controls.Add(pluginList);
        split.Panel2.Controls.Add(details);

        Controls.Add(split);
        Controls.Add(buttons);
        Controls.Add(header);
        Controls.Add(status);

        pluginList.SelectedIndexChanged += (_, _) => ShowSelected();
        LoadPlugins();
    }

    private static Button MakeButton(string label, EventHandler click)
    {
        var button = new Button
        {
            Text = label,
            AutoSize = true,
            Height = 30,
            Margin = new Padding(4)
        };
        button.Click += click;
        return button;
    }

    private void LoadPlugins()
    {
        plugins.Clear();

        foreach (var directory in Directory.GetDirectories(pluginRoot))
        {
            var manifestPath = Path.Combine(directory, "manifest.json");
            if (!File.Exists(manifestPath))
                continue;

            try
            {
                var options = new JsonSerializerOptions { PropertyNameCaseInsensitive = true };
                var plugin = JsonSerializer.Deserialize<PluginInfo>(File.ReadAllText(manifestPath), options);
                if (plugin != null)
                    plugins.Add(plugin);
            }
            catch
            {
                // Invalid manifests are skipped and never executed.
            }
        }

        pluginList.Items.Clear();
        foreach (var plugin in plugins)
            pluginList.Items.Add($"{(plugin.Enabled ? "●" : "○")}  {plugin.Name}  [{plugin.Version}]");

        status.Text = $"{plugins.Count} plugin package(s) found. Packages are managed outside Roblox.";
        ShowSelected();
    }

    private void ShowSelected()
    {
        int index = pluginList.SelectedIndex;
        if (index < 0 || index >= plugins.Count)
        {
            details.Text = "Select a plugin to view its manifest.";
            return;
        }

        var plugin = plugins[index];
        details.Text =
            $"Name: {plugin.Name}\r\n" +
            $"Version: {plugin.Version}\r\n" +
            $"Enabled: {plugin.Enabled}\r\n" +
            $"Description: {plugin.Description}\r\n" +
            $"Entry point: {plugin.EntryPoint}\r\n\r\n" +
            "This manager stores and organizes package files. It does not inject code into Roblox or load modules inside the Roblox process.";
    }

    private void InstallZip()
    {
        using var dialog = new OpenFileDialog
        {
            Filter = "Plugin package (*.zip)|*.zip",
            Title = "Choose a plugin ZIP package"
        };
        if (dialog.ShowDialog() != DialogResult.OK)
            return;

        // Keep staging and final folders on the same volume so the final move is atomic.
        string staging = Path.Combine(pluginRoot, ".install_" + Guid.NewGuid().ToString("N"));

        try
        {
            Directory.CreateDirectory(staging);
            ZipFile.ExtractToDirectory(dialog.FileName, staging);

            string manifestPath = Path.Combine(staging, "manifest.json");
            if (!File.Exists(manifestPath))
                throw new InvalidDataException("ZIP must contain manifest.json at its root.");

            var options = new JsonSerializerOptions { PropertyNameCaseInsensitive = true };
            var plugin = JsonSerializer.Deserialize<PluginInfo>(File.ReadAllText(manifestPath), options)
                         ?? throw new InvalidDataException("Invalid manifest.");

            if (string.IsNullOrWhiteSpace(plugin.Name) ||
                plugin.Name is "." or ".." ||
                plugin.Name != Path.GetFileName(plugin.Name) ||
                plugin.Name.IndexOfAny(Path.GetInvalidFileNameChars()) >= 0)
                throw new InvalidDataException("Plugin name is invalid.");

            string destination = Path.Combine(pluginRoot, plugin.Name);
            if (Directory.Exists(destination))
                throw new IOException("A plugin with this name is already installed.");

            Directory.Move(staging, destination);
            status.Text = $"Installed package: {plugin.Name}. Inspect package files before trusting them.";
            LoadPlugins();
        }
        catch (Exception ex)
        {
            if (Directory.Exists(staging))
                Directory.Delete(staging, true);

            MessageBox.Show(this, ex.Message, "Install failed",
                MessageBoxButtons.OK, MessageBoxIcon.Warning);
        }
    }

    private void RemoveSelected()
    {
        int index = pluginList.SelectedIndex;
        if (index < 0 || index >= plugins.Count)
            return;

        string directory = Path.Combine(pluginRoot, plugins[index].Name);
        if (MessageBox.Show(this, $"Remove {plugins[index].Name}?", "Confirm",
                MessageBoxButtons.YesNo, MessageBoxIcon.Question) != DialogResult.Yes)
            return;

        if (Directory.Exists(directory))
            Directory.Delete(directory, true);

        LoadPlugins();
    }

    private void ToggleSelected()
    {
        int index = pluginList.SelectedIndex;
        if (index < 0 || index >= plugins.Count)
            return;

        var plugin = plugins[index];
        plugin.Enabled = !plugin.Enabled;

        string manifestPath = Path.Combine(pluginRoot, plugin.Name, "manifest.json");
        var options = new JsonSerializerOptions { WriteIndented = true, PropertyNamingPolicy = JsonNamingPolicy.CamelCase };
        File.WriteAllText(manifestPath, JsonSerializer.Serialize(plugin, options));
        LoadPlugins();
    }

    private void OpenFolder()
    {
        Process.Start(new ProcessStartInfo("explorer.exe", pluginRoot) { UseShellExecute = true });
    }
}

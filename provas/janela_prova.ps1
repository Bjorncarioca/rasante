# Janela só da prova: um documento com texto «da pessoa» e o botão «Novo documento». Nada do computador é tocado. Grava o estado final para conferir.
param([string]$saida)
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
$f = New-Object Windows.Forms.Form; $f.Text = 'Prova do Rasante'; $f.WindowState = 'Maximized'; $f.Font = New-Object Drawing.Font('Segoe UI', 13); $f.TopMost = $true
$abas = New-Object Windows.Forms.TabControl; $abas.Dock = 'Fill'
function Novo([string]$nome, [string]$texto) { $p = New-Object Windows.Forms.TabPage; $p.Text = $nome; $t = New-Object Windows.Forms.TextBox; $t.Multiline = $true; $t.Dock = 'Fill'; $t.AcceptsReturn = $true; $t.Text = $texto; $t.AccessibleName = $nome; $p.Controls.Add($t); $abas.TabPages.Add($p); $abas.SelectedTab = $p; [void]$t.Focus() }
$b = New-Object Windows.Forms.Button; $b.Text = 'Novo documento'; $b.Dock = 'Top'; $b.Height = 56; $b.Add_Click({ Novo ('Documento ' + ($abas.TabPages.Count + 1)) '' })
$f.Controls.Add($abas); $f.Controls.Add($b)
Novo 'Contas da pessoa' ((1..12 | ForEach-Object { "conta numero $_ com a senha anotada" }) -join "`r`n")
$guardar = { $abas.TabPages | ForEach-Object { [ordered]@{ nome = $_.Text; texto = $_.Controls[0].Text } } | ConvertTo-Json | Out-File $saida -Encoding utf8 }
$f.Add_FormClosing({ & $guardar }); $r = New-Object Windows.Forms.Timer; $r.Interval = 500; $r.Add_Tick({ & $guardar }); $r.Start()
[void]$f.ShowDialog()

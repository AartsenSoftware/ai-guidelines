# AI Guidelines installer for PowerShell: Windows PowerShell 5.1 and PowerShell 7.
#
# Run from the root of a project:
#
#   install.ps1 [install] [--version X.Y.Z] [--from PATH] [--agents LIST]
#       Install the guidelines. Downloads the release unless --from names a
#       release directory or archive on disk.
#
#   .ai-guidelines/ai-guidelines.ps1 update [--version X.Y.Z] [--from PATH]
#       Update an installation to the latest release, or to the one named,
#       with the configuration it has.
#
#   .ai-guidelines/ai-guidelines.ps1 apply
#       Re-apply .ai-guidelines/config.yml after editing it. Works offline.
#
#   .ai-guidelines/ai-guidelines.ps1 check [--releases PATH]
#       Check the installation: installed files unchanged, configuration and
#       overrides valid, AGENTS.md up to date, and the version not behind.
#       Reads the release list of the latest release unless --releases names
#       a releases.tsv on disk.
#
#   .ai-guidelines/ai-guidelines.ps1 hook [--remove]
#       Write a Git pre-push hook that runs check before every push, or remove
#       it. Each developer chooses this for their own clone.
#
# The options can also be written as -Version, -From, -Agents and -Releases.
# Exit codes: 0 done (check: passed, perhaps with warnings), 1 failure (check:
# a required update is overdue), 2 invalid configuration or override (check:
# also installed files changed).
#
# install.sh is the same installer for Bash. The two must behave identically;
# the test suite compares their results. Change them together.
#
# Keep this file in ASCII: Windows PowerShell reads a script without a byte
# order mark in the ANSI code page of the machine.
#
# Documentation: https://aartsensoftware.github.io/ai-guidelines/

# Everything runs in a child scope, so that `irm ... | iex` leaves nothing behind in the session.
& {
    Set-StrictMode -Version Latest
    $ErrorActionPreference = 'Stop'
    $ProgressPreference = 'SilentlyContinue' # the progress bar slows downloads in Windows PowerShell

    $RepoSlug = 'AartsenSoftware/ai-guidelines'
    $Target = '.ai-guidelines'
    $Config = "$Target/config.yml"
    $StartMark = '<!-- ai-guidelines:start -->'
    $EndMark = '<!-- ai-guidelines:end -->'
    $Lf = [string][char]10
    $Cr = [string][char]13
    $Space = [char[]](9, 10, 11, 12, 13, 32) # what [[:space:]] matches in install.sh
    $Bom = [string][char]0xEF + [string][char]0xBB + [string][char]0xBF
    $Pruned = @('.git', 'node_modules', '.venv', 'venv', '__pycache__', 'vendor', 'dist', 'build', $Target)
    $Root = $ExecutionContext.SessionState.Path.CurrentFileSystemLocation.ProviderPath
    $OnWindows = [System.IO.Path]::DirectorySeparatorChar -eq [char]92
    $RunSh = "bash $Target/ai-guidelines.sh"
    $RunPs = "$Target/ai-guidelines.ps1"
    $HookMark = '# Written by AI Guidelines: runs its check before every push.'
    $Invariant = [System.Globalization.CultureInfo]::InvariantCulture
    $Epoch = New-Object DateTime 1970, 1, 1

    # Files are read and written as ISO 8859-1: one character for each byte. Every byte of a file
    # then passes through unchanged, whatever its encoding, exactly as it does in install.sh.
    # String comparisons on such text are ordinal ([string]::Equals), never culture-aware (-eq).
    $Bytes = [System.Text.Encoding]::GetEncoding(28591)

    $State = @{
        Code       = 0     # exit code, set when the installer stops
        Work       = ''    # temporary directory
        Source     = ''    # directory holding VERSION, router.md and the .tsv tables
        Version    = ''
        Commit     = ''
        Router     = ''
        Files      = $null # rows of files.tsv: id, dimension, path, router condition, extends
        Detect     = $null # rows of detect.tsv: id, kind, pattern, regular expression
        Locked     = $null # rule id -> yes or no
        Languages  = New-Object 'System.Collections.Generic.List[string]'
        Frameworks = New-Object 'System.Collections.Generic.List[string]'
        Agents     = New-Object 'System.Collections.Generic.List[string]'
        Overrides  = New-Object 'System.Collections.Generic.List[object]'
        Selected   = New-Object 'System.Collections.Generic.List[string]' # rule files in use, in router order
        Problems   = 0     # problems found by Test-Override and by check
        Irregular  = New-Object 'System.Collections.Generic.HashSet[string]' ([System.StringComparer]::Ordinal) # see Find-Irregular
    }

    function Write-Note([string]$Message) { [Console]::Error.WriteLine('ai-guidelines: ' + $Message) }

    function Exit-Failure([string]$Message) {
        Write-Note $Message
        $State.Code = 1
        throw 'ai-guidelines: stopped'
    }

    function Exit-Invalid([string]$Message) {
        Write-Note $Message
        $State.Code = 2
        throw 'ai-guidelines: stopped'
    }

    function Show-Usage {
        $lines = @(
            'AI Guidelines installer. Run from the root of a project.'
            ''
            '  install.ps1 [install] [--version X.Y.Z] [--from PATH] [--agents LIST]'
            '      Install the guidelines. Downloads the release unless --from names a'
            '      release directory or archive on disk.'
            ''
            '  .ai-guidelines/ai-guidelines.ps1 update [--version X.Y.Z] [--from PATH]'
            '      Update an installation to the latest release, or to the one named,'
            '      with the configuration it has.'
            ''
            '  .ai-guidelines/ai-guidelines.ps1 apply'
            '      Re-apply .ai-guidelines/config.yml after editing it. Works offline.'
            ''
            '  .ai-guidelines/ai-guidelines.ps1 check [--releases PATH]'
            '      Check the installation: installed files unchanged, configuration and'
            '      overrides valid, AGENTS.md up to date, and the version not behind.'
            '      Reads the release list of the latest release unless --releases names'
            '      a releases.tsv on disk.'
            ''
            '  .ai-guidelines/ai-guidelines.ps1 hook [--remove]'
            '      Write a Git pre-push hook that runs check before every push, or remove'
            '      it. Each developer chooses this for their own clone.'
            ''
            'The options can also be written as -Version, -From, -Agents and -Releases.'
            'Exit codes: 0 done (check: passed, perhaps with warnings), 1 failure (check:'
            'a required update is overdue), 2 invalid configuration or override (check:'
            'also installed files changed).'
            'Documentation: https://aartsensoftware.github.io/ai-guidelines/'
        )
        foreach ($line in $lines) { [Console]::Out.WriteLine($line) }
    }

    # --- files and text ------------------------------------------------------

    # PowerShell and .NET each keep their own current directory, so every path is made absolute.
    function Resolve-Full([string]$Path) {
        return [System.IO.Path]::GetFullPath([System.IO.Path]::Combine($Root, $Path))
    }

    function Test-File([string]$Path) { return [System.IO.File]::Exists((Resolve-Full $Path)) }

    function Test-Directory([string]$Path) { return [System.IO.Directory]::Exists((Resolve-Full $Path)) }

    function Read-Text([string]$Path) {
        return $Bytes.GetString([System.IO.File]::ReadAllBytes((Resolve-Full $Path)))
    }

    function Write-Text([string]$Path, [string]$Text) {
        [System.IO.File]::WriteAllBytes((Resolve-Full $Path), $Bytes.GetBytes($Text))
    }

    function Copy-File([string]$From, [string]$To) {
        $destination = Resolve-Full $To
        [void][System.IO.Directory]::CreateDirectory([System.IO.Path]::GetDirectoryName($destination))
        [System.IO.File]::Copy((Resolve-Full $From), $destination, $true)
    }

    # Text that came from a file of the project, as readable characters for a message.
    function Get-Display([string]$Text) { return [System.Text.Encoding]::UTF8.GetString($Bytes.GetBytes($Text)) }

    # The lines of a text as `read` and awk see them: split at LF, without a final empty line.
    function Split-Line([string]$Text) {
        $lines = New-Object 'System.Collections.Generic.List[string]'
        if ($Text.Length -gt 0) {
            if ($Text[$Text.Length - 1] -eq [char]10) { $Text = $Text.Substring(0, $Text.Length - 1) }
            $lines.AddRange([string[]]$Text.Split([char]10))
        }
        return , $lines
    }

    function Test-CrEnding([string]$Text) { # does any line end in CR?
        if ($Text.Length -eq 0) { return $false }
        return $Text.Contains($Cr + $Lf) -or $Text[$Text.Length - 1] -eq [char]13
    }

    function Get-Sha256([string]$Path) {
        $sha = [System.Security.Cryptography.SHA256]::Create()
        try {
            $hash = $sha.ComputeHash([System.IO.File]::ReadAllBytes((Resolve-Full $Path)))
        }
        finally {
            $sha.Dispose()
        }
        return [System.BitConverter]::ToString($hash).Replace('-', '').ToLowerInvariant()
    }

    # --- release payload -----------------------------------------------------

    function Expand-Release([string]$Archive) { # returns the payload directory
        $tar = $null
        if ($OnWindows -and $env:SystemRoot) {
            # Windows ships bsdtar here. A GNU tar earlier on the path reads C:\ as a host name.
            $candidate = [System.IO.Path]::Combine($env:SystemRoot, 'System32', 'tar.exe')
            if ([System.IO.File]::Exists($candidate)) { $tar = $candidate }
        }
        if ($null -eq $tar) {
            $command = Get-Command tar -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
            if ($null -eq $command) { Exit-Failure 'tar is needed to unpack a release archive; or pass --from DIRECTORY' }
            $tar = $command.Path
        }
        & $tar -xzf (Resolve-Full $Archive) -C $State.Work | Out-Null
        if ($LASTEXITCODE -ne 0) { Exit-Failure "could not unpack $Archive" }
        return $State.Work + '/ai-guidelines'
    }

    function Assert-Checksum([string]$Archive, [string]$ChecksumFile) {
        $expected = ''
        $lines = Split-Line (Read-Text $ChecksumFile)
        if ($lines.Count -gt 0) { $expected = $lines[0].Split([char]32)[0] }
        $actual = Get-Sha256 $Archive
        if (-not [string]::Equals($expected, $actual)) {
            Exit-Failure "checksum mismatch for ${Archive}: expected $expected, got $actual"
        }
    }

    function Save-Download([string]$Url, [string]$Path, [string]$Problem) {
        try {
            Invoke-WebRequest -UseBasicParsing -Uri $Url -OutFile (Resolve-Full $Path)
        }
        catch {
            Write-Note $_.Exception.Message
            Exit-Failure $Problem
        }
    }

    function Enable-Tls12 {
        try {
            # Windows PowerShell does not offer TLS 1.2 by default; GitHub requires it.
            [System.Net.ServicePointManager]::SecurityProtocol = [System.Net.ServicePointManager]::SecurityProtocol -bor [System.Net.SecurityProtocolType]::Tls12
        }
        catch {
            Write-Note 'could not switch on TLS 1.2; the download may fail'
        }
    }

    function Find-Payload([string]$From, [string]$Version) { # sets the source and reads it
        $State.Work = [System.IO.Path]::Combine([System.IO.Path]::GetTempPath(), 'ai-guidelines-' + [System.Guid]::NewGuid().ToString('N'))
        [void][System.IO.Directory]::CreateDirectory($State.Work)
        if ($From.Length -gt 0) {
            if (Test-Directory $From) {
                $State.Source = $From
            }
            elseif (Test-File $From) {
                if (Test-File "$From.sha256") { Assert-Checksum $From "$From.sha256" }
                $State.Source = Expand-Release $From
            }
            else {
                Exit-Failure "--from ${From}: no such file or directory"
            }
        }
        else {
            if ($Version -ceq 'latest') {
                $base = "https://github.com/$RepoSlug/releases/latest/download"
            }
            else {
                $base = "https://github.com/$RepoSlug/releases/download/v$Version"
            }
            Enable-Tls12
            $archive = $State.Work + '/ai-guidelines.tar.gz'
            Write-Note "downloading $base/ai-guidelines.tar.gz"
            Save-Download "$base/ai-guidelines.tar.gz" $archive "could not download the release ($Version)"
            Save-Download "$base/ai-guidelines.tar.gz.sha256" "$archive.sha256" "could not download the release checksum ($Version)"
            Assert-Checksum $archive "$archive.sha256"
            $State.Source = Expand-Release $archive
        }
        Read-Source
    }

    function Read-Table([string]$Name) {
        $rows = New-Object 'System.Collections.Generic.List[string[]]'
        foreach ($line in (Split-Line (Read-Text ($State.Source + '/' + $Name)))) {
            $rows.Add([string[]]$line.Split([char]9))
        }
        return , $rows
    }

    function Read-Source { # checks that the source is a release and reads its tables
        $source = $State.Source
        foreach ($name in @('VERSION', 'COMMIT', 'router.md', 'files.tsv', 'detect.tsv', 'rules.tsv')) {
            if (-not (Test-File "$source/$name")) {
                Exit-Failure "$source is not a release of the guidelines: $name is missing"
            }
        }
        $State.Version = (Read-Text "$source/VERSION").TrimEnd([char]10)
        $State.Commit = (Read-Text "$source/COMMIT").TrimEnd([char]10)
        $State.Router = Read-Text "$source/router.md"
        $State.Files = Read-Table 'files.tsv'
        $State.Detect = Read-Table 'detect.tsv'
        $State.Locked = New-Object 'System.Collections.Generic.Dictionary[string,string]'
        foreach ($row in (Read-Table 'rules.tsv')) {
            if ($row.Length -ge 3 -and -not $State.Locked.ContainsKey($row[0])) { $State.Locked[$row[0]] = $row[2] }
        }
    }

    function Get-FileField([string]$Id, [int]$Column) { # a column of files.tsv, counted from 1
        foreach ($row in $State.Files) {
            if ([string]::Equals($row[0], $Id) -and $row.Length -ge $Column) { return $row[$Column - 1] }
        }
        return ''
    }

    # --- detection -----------------------------------------------------------

    # Lists the files of the project the way `find .` prints them, skipping what install.sh prunes.
    function Add-ProjectFile([string]$Directory, [string]$Relative, $Found) {
        try {
            $entries = [System.IO.DirectoryInfo]::new($Directory).GetFileSystemInfos()
        }
        catch {
            Write-Note "cannot read ${Relative}: $($_.Exception.Message)"
            return
        }
        foreach ($entry in $entries) {
            if ($Pruned -ccontains $entry.Name) { continue }
            if (($entry.Attributes -band [System.IO.FileAttributes]::Directory) -ne 0) {
                # A link to a directory is not followed, as with find.
                if (($entry.Attributes -band [System.IO.FileAttributes]::ReparsePoint) -ne 0) { continue }
                Add-ProjectFile $entry.FullName ($Relative + '/' + $entry.Name) $Found
            }
            else {
                $Found.Add($Relative + '/' + $entry.Name)
            }
        }
    }

    # Translates a pattern of `find -name` or `find -path` to a regular expression.
    function ConvertTo-Pattern([string]$Glob) {
        $out = New-Object System.Text.StringBuilder
        [void]$out.Append('\A')
        $i = 0
        while ($i -lt $Glob.Length) {
            $c = [string]$Glob[$i]
            $close = -1
            if ($c -ceq '[' -and $i + 2 -lt $Glob.Length) { $close = $Glob.IndexOf([char]93, $i + 2) }
            if ($c -ceq '*') {
                [void]$out.Append('.*')
            }
            elseif ($c -ceq '?') {
                [void]$out.Append('.')
            }
            elseif ($close -gt 0) {
                $set = $Glob.Substring($i + 1, $close - $i - 1).Replace('\', '\\').Replace('[', '\[')
                if ($set[0] -eq [char]33) { $set = '^' + $set.Substring(1) } elseif ($set[0] -eq [char]94) { $set = '\' + $set }
                [void]$out.Append('[').Append($set).Append(']')
                $i = $close
            }
            else {
                [void]$out.Append([regex]::Escape($c))
            }
            $i++
        }
        [void]$out.Append('\z')
        return $out.ToString()
    }

    function Test-Content([string]$Path, [regex]$Expression) { # does a line of the file match?
        try {
            $text = Read-Text $Path
        }
        catch {
            Write-Note "cannot read ${Path}: $($_.Exception.Message)"
            return $false
        }
        foreach ($line in (Split-Line $text)) {
            if ($Expression.IsMatch($line)) { return $true }
        }
        return $false
    }

    function Find-Technology { # the ids of the languages and frameworks found in the project
        $files = New-Object 'System.Collections.Generic.List[string]'
        Add-ProjectFile $Root '.' $files
        $found = New-Object 'System.Collections.Generic.List[string]'
        $singleLine = [System.Text.RegularExpressions.RegexOptions]::Singleline
        $anyCase = [System.Text.RegularExpressions.RegexOptions]::IgnoreCase -bor [System.Text.RegularExpressions.RegexOptions]::CultureInvariant
        foreach ($row in $State.Detect) {
            if ($row.Length -lt 4) { continue }
            $id = $row[0]
            $kind = $row[1]
            if ($found.Contains($id)) { continue }
            if (@('name', 'path', 'contains-name', 'contains-path') -cnotcontains $kind) { continue }
            $byName = $kind -ceq 'name' -or $kind -ceq 'contains-name'
            if ($byName) { $glob = $row[2] } else { $glob = './' + $row[2] }
            $pattern = [regex]::new((ConvertTo-Pattern $glob), $singleLine)
            $content = $null
            if ($kind -clike 'contains-*') {
                try {
                    $content = [regex]::new($row[3], $anyCase)
                }
                catch {
                    Write-Note "cannot use the pattern for ${id}: $($_.Exception.Message)"
                    continue
                }
            }
            foreach ($file in $files) {
                if ($byName) { $subject = $file.Substring($file.LastIndexOf([char]47) + 1) } else { $subject = $file }
                if (-not $pattern.IsMatch($subject)) { continue }
                if ($null -eq $content -or (Test-Content $file $content)) {
                    $found.Add($id)
                    break
                }
            }
        }
        $found.Sort([System.StringComparer]::Ordinal)
        return , $found
    }

    # --- configuration -------------------------------------------------------

    function ConvertTo-List([string]$Value) { # "[A, B]" -> A, B; $null for anything else
        if ($Value.Length -lt 2 -or $Value[0] -ne [char]91 -or $Value[$Value.Length - 1] -ne [char]93) { return $null }
        $list = New-Object 'System.Collections.Generic.List[string]'
        $inner = $Value.Substring(1, $Value.Length - 2).Replace(',', ' ')
        foreach ($word in $inner.Split($Space, [System.StringSplitOptions]::RemoveEmptyEntries)) { $list.Add($word) }
        return , $list
    }

    function ConvertTo-Value([string]$Text) { # a value of an override, without its quotes
        $value = $Text.Trim($Space)
        if ($value.Length -ge 2) {
            $first = $value[0]
            $last = $value[$value.Length - 1]
            if (($first -eq [char]34 -and $last -eq [char]34) -or ($first -eq [char]39 -and $last -eq [char]39)) {
                $value = $value.Substring(1, $value.Length - 2)
            }
        }
        return $value.Replace([string][char]9, ' ')
    }

    function Add-Override($Entry) { # an empty value is written as "-", as in install.sh
        foreach ($key in @('Rule', 'Action', 'With', 'Reason')) {
            if ($Entry[$key].Length -eq 0) { $Entry[$key] = '-' }
        }
        $State.Overrides.Add($Entry)
    }

    function Read-Config { # fills the languages, frameworks, agents and overrides from config.yml
        $sp = '[ \t\n\v\f\r]'
        $item = '^' + $sp + $sp + '-' + $sp + 'rule:' + $sp + '*(.*)$'
        $field = '^' + $sp + '{4}(action|with|reason):' + $sp + '*(.*)$'
        $top = '^([a-z]+):' + $sp + '*(.*)$'
        $State.Overrides.Clear()
        $open = $null
        $inOverrides = $false
        $number = 0

        foreach ($raw in (Split-Line (Read-Text $Config))) {
            $number++
            $line = $raw
            # An editor on Windows may have put a byte order mark in front of the first line.
            if ($number -eq 1 -and $line.StartsWith($Bom, [System.StringComparison]::Ordinal)) { $line = $line.Substring(3) }
            if ($line.Length -gt 0 -and $line[$line.Length - 1] -eq [char]13) { $line = $line.Substring(0, $line.Length - 1) }
            $bare = $line.Trim($Space)
            if ($bare.Length -eq 0 -or $bare[0] -eq [char]35) { continue }
            $where = "$Config line ${number}:"

            if ($line -cmatch $item) {
                $value = $Matches[1]
                if (-not $inOverrides) { Exit-Invalid "$where an override outside the overrides list" }
                if ($null -ne $open) { Add-Override $open }
                $open = @{ Line = $number; Rule = (ConvertTo-Value $value); Action = ''; With = ''; Reason = '' }
            }
            elseif ($line -cmatch $field) {
                $key = $Matches[1]
                $value = $Matches[2]
                if ($null -eq $open) { Exit-Invalid "$where '$key' does not belong to an override" }
                if ($key -ceq 'action') { $open.Action = ConvertTo-Value $value }
                elseif ($key -ceq 'with') { $open.With = ConvertTo-Value $value }
                else { $open.Reason = ConvertTo-Value $value }
            }
            elseif ($line -cmatch $top) {
                $key = $Matches[1]
                $value = $Matches[2].Trim($Space)
                if ($null -ne $open) { Add-Override $open }
                $open = $null
                $inOverrides = $false
                if ($key -ceq 'languages') {
                    $list = ConvertTo-List $value
                    if ($null -eq $list) { Exit-Invalid "$where write languages as a list, such as [PY, JS]" }
                    $State.Languages = $list
                }
                elseif ($key -ceq 'frameworks') {
                    $list = ConvertTo-List $value
                    if ($null -eq $list) { Exit-Invalid "$where write frameworks as a list, such as [PY-FASTAPI]" }
                    $State.Frameworks = $list
                }
                elseif ($key -ceq 'agents') {
                    $list = ConvertTo-List $value
                    if ($null -eq $list) { Exit-Invalid "$where write agents as a list, such as [claude]" }
                    $State.Agents = $list
                }
                elseif ($key -ceq 'overrides') {
                    if ($value.Length -eq 0) { $inOverrides = $true }
                    elseif (-not [string]::Equals($value, '[]')) { Exit-Invalid "$where write overrides as a list of items, or as []" }
                }
                else {
                    Exit-Invalid "$where unknown setting '$key'"
                }
            }
            else {
                Exit-Invalid ("$where not understood: " + (Get-Display $bare))
            }
        }
        if ($null -ne $open) { Add-Override $open }
    }

    function Write-Config { # first installation only
        $lines = @(
            '# AI Guidelines configuration.'
            '# After editing this file, apply it:'
            '#   bash .ai-guidelines/ai-guidelines.sh apply'
            '#   PowerShell: .ai-guidelines/ai-guidelines.ps1 apply'
            '# Documentation: https://aartsensoftware.github.io/ai-guidelines/'
            ''
            ('languages: [' + ($State.Languages -join ', ') + ']')
            ('frameworks: [' + ($State.Frameworks -join ', ') + ']')
            ('agents: [' + ($State.Agents -join ', ') + ']')
            ''
            '# Overrides waive or replace a rule for this project. Each needs a reason.'
            '# Locked rules cannot be overridden. Write every value on one line.'
            '#'
            '# overrides:'
            '#   - rule: PY-TOOL-001'
            '#     action: replace'
            '#     with: Lint the code with Flake8.'
            '#     reason: The code base predates Ruff.'
            '#   - rule: PY-DOC-001'
            '#     action: waive'
            '#     reason: Generated code that is documented at its source.'
            'overrides: []'
        )
        [void][System.IO.Directory]::CreateDirectory((Resolve-Full $Target))
        Write-Text $Config (($lines -join $Lf) + $Lf)
    }

    function Select-RuleFile { # fills the selection from the configuration, adding what the choices build on
        $missing = ''
        foreach ($id in $State.Languages) {
            if ((Get-FileField $id 2) -cne 'language') { $missing += ' language:' + $id }
        }
        foreach ($id in $State.Frameworks) {
            if ((Get-FileField $id 2) -cne 'framework') { $missing += ' framework:' + $id }
        }
        if ($missing.Length -gt 0) {
            Exit-Invalid ("$Config names rule files that version $($State.Version) does not have:" + (Get-Display $missing))
        }
        $wanted = New-Object 'System.Collections.Generic.List[string]'
        $wanted.AddRange($State.Languages)
        $wanted.AddRange($State.Frameworks)
        $i = 0
        while ($i -lt $wanted.Count) {
            $current = $wanted[$i]
            foreach ($parent in (Get-FileField $current 5).Split([char]44)) {
                if ($parent.Length -gt 0 -and $parent -cne '-' -and -not $wanted.Contains($parent)) { $wanted.Add($parent) }
            }
            $i++
        }
        $State.Selected.Clear()
        foreach ($row in $State.Files) {
            if ($row.Length -lt 2) { continue }
            if ($row[1] -ceq 'base' -or $wanted.Contains($row[0])) { $State.Selected.Add($row[0]) }
        }
    }

    function Assert-Agent {
        foreach ($agent in $State.Agents) {
            if (-not [string]::Equals($agent, 'claude')) {
                Exit-Invalid ("${Config}: unknown agent '" + (Get-Display $agent) + "'; this version supports: claude")
            }
        }
    }

    function Test-Override { # reports every problem in the overrides and adds them to the problems
        $problems = 0
        $seen = New-Object 'System.Collections.Generic.List[string]'
        foreach ($entry in $State.Overrides) {
            $where = "$Config line $($entry.Line):"
            $rule = Get-Display $entry.Rule
            if ([string]::Equals($entry.Rule, '-')) {
                Write-Note "$where the override names no rule"
                $problems++
                continue
            }
            if (-not $State.Locked.ContainsKey($entry.Rule)) {
                Write-Note "$where override of $rule refused: version $($State.Version) has no such rule"
                $problems++
                continue
            }
            if ($State.Locked[$entry.Rule] -ceq 'yes') {
                Write-Note "$where override of $rule refused: the rule is locked and cannot be overridden"
                $problems++
                continue
            }
            if ($seen.Contains($entry.Rule)) {
                Write-Note "$where $rule is overridden twice"
                $problems++
            }
            $seen.Add($entry.Rule)
            if ([string]::Equals($entry.Reason, '-')) {
                Write-Note "$where override of $rule refused: it gives no reason"
                $problems++
            }
            if ([string]::Equals($entry.Action, 'waive')) {
                if (-not [string]::Equals($entry.With, '-')) {
                    Write-Note "$where override of ${rule}: 'with' is only for action replace"
                    $problems++
                }
            }
            elseif ([string]::Equals($entry.Action, 'replace')) {
                if ([string]::Equals($entry.With, '-')) {
                    Write-Note "$where override of ${rule}: action replace needs 'with'"
                    $problems++
                }
            }
            else {
                Write-Note "$where override of ${rule}: action must be waive or replace"
                $problems++
            }
        }
        $State.Problems += $problems
    }

    function Assert-Override {
        $State.Problems = 0
        Test-Override
        if ($State.Problems -gt 0) {
            Exit-Invalid "$($State.Problems) problem(s) in the overrides; nothing was changed"
        }
    }

    # --- writing into the project --------------------------------------------

    function Copy-Release { # copies the selected rule files and the release tables into the project
        $source = $State.Source
        if (-not (Test-File "$source/ai-guidelines.sh")) {
            Exit-Failure "$source is not a release of the guidelines: ai-guidelines.sh is missing"
        }
        foreach ($name in @('rules', 'release')) {
            $directory = Resolve-Full "$Target/$name"
            if ([System.IO.Directory]::Exists($directory)) { [System.IO.Directory]::Delete($directory, $true) }
            [void][System.IO.Directory]::CreateDirectory($directory)
        }
        foreach ($id in $State.Selected) {
            $path = Get-FileField $id 3
            Copy-File "$source/rules/$path" "$Target/rules/$path"
            if (Test-File "$source/rules/reference/$path") {
                Copy-File "$source/rules/reference/$path" "$Target/rules/reference/$path"
            }
        }
        if (Test-File "$source/rules/NOTICE") { Copy-File "$source/rules/NOTICE" "$Target/rules/NOTICE" }
        foreach ($name in @('VERSION', 'COMMIT', 'router.md', 'files.tsv', 'detect.tsv', 'rules.tsv')) {
            Copy-File "$source/$name" "$Target/release/$name"
        }
        Copy-File "$source/ai-guidelines.sh" "$Target/ai-guidelines.sh"
        if (Test-File "$source/ai-guidelines.ps1") { Copy-File "$source/ai-guidelines.ps1" "$Target/ai-guidelines.ps1" }
        if (-not $OnWindows) {
            # Windows has no executable bit; elsewhere the Bash script is made executable, as install.sh does.
            & chmod '+x' (Resolve-Full "$Target/ai-guidelines.sh") | Out-Null
        }
        $lines = @(
            '# Keep the installed files byte-identical on every platform, so their checksums stay valid.'
            '* -text'
        )
        Write-Text "$Target/.gitattributes" (($lines -join $Lf) + $Lf)
    }

    function Format-Block { # the managed block for AGENTS.md, with LF line endings
        $out = New-Object System.Text.StringBuilder
        [void]$out.Append($StartMark).Append($Lf)
        [void]$out.Append("<!-- Managed by AI Guidelines. Do not edit this block: change $Config and apply it with $Target/ai-guidelines.sh or .ps1. -->").Append($Lf)
        foreach ($line in (Split-Line $State.Router)) {
            if ([string]::Equals($line, '{{routes}}')) {
                foreach ($id in $State.Selected) {
                    [void]$out.Append('| ').Append((Get-FileField $id 4)).Append(' | `').Append($Target).Append('/rules/').Append((Get-FileField $id 3)).Append('` |').Append($Lf)
                }
            }
            elseif ([string]::Equals($line, '{{overrides}}')) {
                if ($State.Overrides.Count -eq 0) { [void]$out.Append('None.').Append($Lf) }
                foreach ($entry in $State.Overrides) {
                    if ([string]::Equals($entry.Action, 'replace')) {
                        [void]$out.Append('- **').Append($entry.Rule).Append('** is replaced by: ').Append($entry.With).Append(' Reason: ').Append($entry.Reason).Append($Lf)
                    }
                    else {
                        [void]$out.Append('- **').Append($entry.Rule).Append('** does not apply in this project. Reason: ').Append($entry.Reason).Append($Lf)
                    }
                }
            }
            else {
                [void]$out.Append($line).Append($Lf)
            }
        }
        [void]$out.Append($EndMark).Append($Lf)
        return $out.ToString()
    }

    # Puts the block into a file: in place of the block that is there, or else at the end.
    function Write-Block([string]$File, [string]$Block, [string]$Heading) {
        if (-not (Test-File $File)) {
            if ($Heading.Length -gt 0) { Write-Text $File ($Heading + $Lf + $Lf + $Block) } else { Write-Text $File $Block }
            return
        }
        $old = Read-Text $File
        # A Windows checkout has CRLF line endings; keep whatever the file uses.
        $eol = ''
        if (Test-CrEnding $old) { $eol = $Cr }
        $blockLines = Split-Line $Block
        $out = New-Object System.Text.StringBuilder
        $starts = 0
        $ends = 0
        $inside = $false
        $bad = $false
        foreach ($raw in (Split-Line $old)) {
            $line = $raw
            if ($line.Length -gt 0 -and $line[$line.Length - 1] -eq [char]13) { $line = $line.Substring(0, $line.Length - 1) }
            if ([string]::Equals($line, $StartMark)) {
                $starts++
                if ($starts -eq 1) {
                    foreach ($text in $blockLines) { [void]$out.Append($text).Append($eol).Append($Lf) }
                    $inside = $true
                }
            }
            elseif ([string]::Equals($line, $EndMark)) {
                $ends++
                if (-not $inside) { $bad = $true }
                $inside = $false
            }
            elseif (-not $inside) {
                [void]$out.Append($raw).Append($Lf)
            }
        }
        if ($starts -eq 0 -and $ends -eq 0) {
            [void]$out.Append($eol).Append($Lf)
            foreach ($text in $blockLines) { [void]$out.Append($text).Append($eol).Append($Lf) }
        }
        elseif ($starts -ne 1 -or $ends -ne 1 -or $inside -or $bad) {
            Exit-Failure "${File}: the ai-guidelines markers are damaged; repair or remove them"
        }
        Write-Text $File $out.ToString()
    }

    function Write-AgentFile {
        $heading = '# Agent instructions' + $Lf + $Lf + 'Project-specific instructions go outside the managed block below.'
        Write-Block 'AGENTS.md' (Format-Block) $heading
        foreach ($agent in $State.Agents) {
            if (-not [string]::Equals($agent, 'claude')) { continue }
            # Claude Code ignores AGENTS.md when the project has a CLAUDE.md, so that file imports it.
            # The import is a plain line, without markers: Claude Code strips HTML comments from
            # CLAUDE.md, and an import between comment lines is not documented to work.
            $import = '@AGENTS.md'
            if (-not (Test-File 'CLAUDE.md')) {
                Write-Text 'CLAUDE.md' ($import + $Lf)
                continue
            }
            $text = Read-Text 'CLAUDE.md'
            $present = $false
            foreach ($line in (Split-Line ($text.Replace($Cr, '')))) {
                if ([string]::Equals($line, $import)) { $present = $true }
            }
            if (-not $present) {
                if (Test-CrEnding $text) { $eol = $Cr + $Lf } else { $eol = $Lf }
                Write-Text 'CLAUDE.md' ($text + $eol + $import + $eol)
            }
        }
    }

    function Add-TreeFile([string]$Directory, $Found) { # like `find DIRECTORY -type f`
        foreach ($entry in [System.IO.DirectoryInfo]::new((Resolve-Full $Directory)).GetFileSystemInfos()) {
            if (($entry.Attributes -band [System.IO.FileAttributes]::Directory) -ne 0) {
                Add-TreeFile ($Directory + '/' + $entry.Name) $Found
            }
            else {
                $Found.Add($Directory + '/' + $entry.Name)
            }
        }
    }

    function Write-Lock {
        $files = New-Object 'System.Collections.Generic.List[string]'
        Add-TreeFile "$Target/rules" $files
        Add-TreeFile "$Target/release" $files
        foreach ($entry in [System.IO.DirectoryInfo]::new((Resolve-Full $Target)).GetFileSystemInfos()) {
            $isFile = ($entry.Attributes -band [System.IO.FileAttributes]::Directory) -eq 0
            if ($isFile -and $entry.Name.StartsWith('ai-guidelines.', [System.StringComparison]::Ordinal)) {
                $files.Add($Target + '/' + $entry.Name)
            }
        }
        $files.Sort([System.StringComparer]::Ordinal)
        $out = New-Object System.Text.StringBuilder
        [void]$out.Append('{').Append($Lf)
        [void]$out.Append('  "version": "').Append($State.Version).Append('",').Append($Lf)
        [void]$out.Append('  "commit": "').Append($State.Commit).Append('",').Append($Lf)
        [void]$out.Append('  "files": {')
        $first = $true
        foreach ($file in $files) {
            if ($first) { $first = $false } else { [void]$out.Append(',') }
            [void]$out.Append($Lf).Append('    "').Append($file.Substring($Target.Length + 1)).Append('": "').Append((Get-Sha256 $file)).Append('"')
        }
        [void]$out.Append($Lf).Append('  }').Append($Lf).Append('}').Append($Lf)
        Write-Text "$Target/lock.json" $out.ToString()
    }

    function Write-Summary {
        Write-Note "version $($State.Version) is in place"
        foreach ($id in $State.Selected) {
            Write-Note ('  ' + $id + '  ' + $Target + '/rules/' + (Get-FileField $id 3))
        }
        if ($State.Overrides.Count -gt 0) {
            Write-Note "  $($State.Overrides.Count) override(s) written to AGENTS.md"
        }
    }

    # --- checking an installation --------------------------------------------

    # Lists every entry under a directory that is not a directory, like `find DIRECTORY ! -type d`:
    # path -> $true for a regular file, $false for a link. Links, also to directories, are not followed.
    function Add-CheckEntry([string]$Path, $Found) {
        $full = Resolve-Full $Path
        $info = New-Object System.IO.DirectoryInfo $full
        if (-not $info.Exists) {
            $file = New-Object System.IO.FileInfo $full
            if ($file.Exists) { $Found[$Path] = ($file.Attributes -band [System.IO.FileAttributes]::ReparsePoint) -eq 0 }
            return
        }
        if (($info.Attributes -band [System.IO.FileAttributes]::ReparsePoint) -ne 0) {
            $Found[$Path] = $false
            return
        }
        foreach ($entry in $info.GetFileSystemInfos()) {
            $isLink = ($entry.Attributes -band [System.IO.FileAttributes]::ReparsePoint) -ne 0
            $isDirectory = ($entry.Attributes -band [System.IO.FileAttributes]::Directory) -ne 0
            if ($isDirectory -and -not $isLink) { Add-CheckEntry ($Path + '/' + $entry.Name) $Found }
            else { $Found[$Path + '/' + $entry.Name] = -not $isLink }
        }
    }

    # .NET does not tell a named pipe or a device from a regular file, and reading one may never end.
    # Outside Windows, `find` names the entries under the installation that are neither.
    function Find-Irregular {
        $State.Irregular.Clear()
        if ($OnWindows) { return }
        $roots = New-Object 'System.Collections.Generic.List[string]'
        foreach ($entry in [System.IO.DirectoryInfo]::new((Resolve-Full $Target)).GetFileSystemInfos()) {
            $roots.Add($Target + '/' + $entry.Name)
        }
        if ($roots.Count -eq 0) { return }
        # A native command starts in the current location, which is $Root.
        try {
            $lines = @(& find $roots '!' '-type' 'd' '!' '-type' 'f')
        }
        catch {
            Exit-Failure 'find is needed and is not on the path'
        }
        # Without a complete answer, a named pipe could pass for a file and be opened.
        if ($LASTEXITCODE -ne 0) { Exit-Failure 'could not tell which files are regular: find failed' }
        foreach ($line in $lines) { [void]$State.Irregular.Add([string]$line) }
    }

    # With -Optional, a failing find answers "no" instead of stopping check: for a file check can do without.
    function Test-FileFollowed([string]$Path, [switch]$Optional) { # like `test -f`: a regular file, perhaps behind a link?
        if (-not (Test-File $Path)) { return $false }
        if ($OnWindows) { return $true }
        $failed = $false
        try {
            $found = @(& find -L (Resolve-Full $Path) -prune -type f)
            $failed = $LASTEXITCODE -ne 0
        }
        catch {
            if (-not $Optional) { Exit-Failure 'find is needed and is not on the path' }
            return $false
        }
        if ($failed) {
            if (-not $Optional) { Exit-Failure 'could not tell which files are regular: find failed' }
            return $false
        }
        return $found.Count -gt 0
    }

    function Test-Regular([string]$Path) { # a regular file, not a link?
        $file = New-Object System.IO.FileInfo (Resolve-Full $Path)
        return $file.Exists -and ($file.Attributes -band [System.IO.FileAttributes]::ReparsePoint) -eq 0 -and -not $State.Irregular.Contains($Path)
    }

    function Test-InstalledFile { # reports installed files that differ from lock.json
        Find-Irregular
        $found = New-Object 'System.Collections.Generic.Dictionary[string,bool]' ([System.StringComparer]::Ordinal)
        foreach ($directory in @("$Target/rules", "$Target/release")) { Add-CheckEntry $directory $found }
        foreach ($entry in [System.IO.DirectoryInfo]::new((Resolve-Full $Target)).GetFileSystemInfos()) {
            if ($entry.Name.StartsWith('ai-guidelines.', [System.StringComparison]::Ordinal)) { Add-CheckEntry ($Target + '/' + $entry.Name) $found }
        }
        foreach ($path in @($found.Keys)) {
            if ($State.Irregular.Contains($path)) { $found[$path] = $false }
        }
        $lockVersion = ''
        $listed = New-Object 'System.Collections.Generic.HashSet[string]' ([System.StringComparer]::Ordinal)
        $lock = New-Object System.IO.FileInfo (Resolve-Full "$Target/lock.json")
        if (-not (Test-Regular "$Target/lock.json")) {
            if ($lock.Exists -or ($lock.Attributes -ne -1 -and ($lock.Attributes -band [System.IO.FileAttributes]::ReparsePoint) -ne 0)) {
                Write-Note "$Target/lock.json is not a regular file"
            }
            else {
                Write-Note "$Target/lock.json is missing"
            }
            $State.Problems++
        }
        else {
            foreach ($raw in (Split-Line (Read-Text "$Target/lock.json"))) {
                $line = $raw
                if ($line.Length -gt 0 -and $line[$line.Length - 1] -eq [char]13) { $line = $line.Substring(0, $line.Length - 1) }
                if ($line -cmatch '^  "version": "([^"]*)",?$') { $lockVersion = $Matches[1]; continue }
                if ($line -cnotmatch '^    "([^"]+)": "([0-9a-f]+)",?$') { continue }
                $file = $Target + '/' + $Matches[1]
                $expected = $Matches[2]
                [void]$listed.Add($file)
                if (-not $found.ContainsKey($file)) {
                    Write-Note ((Get-Display $file) + ' is missing')
                    $State.Problems++
                }
                elseif (-not $found[$file] -or -not [string]::Equals((Get-Sha256 $file), $expected)) {
                    Write-Note ((Get-Display $file) + ' was changed after it was installed')
                    $State.Problems++
                }
            }
        }
        $paths = New-Object 'System.Collections.Generic.List[string]'
        $paths.AddRange([string[]]@($found.Keys))
        $paths.Sort([System.StringComparer]::Ordinal)
        # Without lock.json there is no telling which files the installer wrote.
        if (-not (Test-Regular "$Target/lock.json")) { $paths.Clear() }
        foreach ($file in $paths) {
            if (-not $listed.Contains($file)) {
                Write-Note ($file + ' was not installed by the guidelines')
                $State.Problems++
            }
        }
        if ($State.Problems -gt 0) {
            $hint = 'update'
            if ($lockVersion.Length -gt 0) { $hint = 'update --version ' + (Get-Display $lockVersion) }
            Write-Note "put project-specific changes in $Config, and restore the installed files with: $RunSh $hint (PowerShell: $RunPs $hint)"
        }
    }

    function Test-Block { # reports a managed block in AGENTS.md that config.yml would not give
        $current = New-Object System.Text.StringBuilder
        $starts = 0
        $ends = 0
        $inside = $false
        $bad = $false
        if (Test-FileFollowed 'AGENTS.md') {
            foreach ($raw in (Split-Line (Read-Text 'AGENTS.md'))) {
                $line = $raw
                if ($line.Length -gt 0 -and $line[$line.Length - 1] -eq [char]13) { $line = $line.Substring(0, $line.Length - 1) }
                if ([string]::Equals($line, $StartMark)) {
                    $starts++
                    if ($inside) { $bad = $true }
                    $inside = $true
                }
                if ($inside -and $starts -eq 1) { [void]$current.Append($line).Append($Lf) }
                if ([string]::Equals($line, $EndMark)) {
                    $ends++
                    if (-not $inside) { $bad = $true }
                    $inside = $false
                }
            }
        }
        if (($starts -ne 0 -or $ends -ne 0) -and ($starts -ne 1 -or $ends -ne 1 -or $inside -or $bad)) {
            Write-Note "AGENTS.md: the ai-guidelines markers are damaged; repair or remove them, then apply $Config with: $RunSh apply (PowerShell: $RunPs apply)"
            $State.Problems++
            return
        }
        if (-not [string]::Equals((Format-Block), $current.ToString())) {
            Write-Note "AGENTS.md: the managed block is not what $Config gives; apply it with: $RunSh apply (PowerShell: $RunPs apply)"
            $State.Problems++
        }
    }

    function Get-Day([string]$Text) { # days since 1970-01-01 for a real date written as YYYY-MM-DD, or $null
        if ($Text -cnotmatch '^[0-9]{4}-[0-9]{2}-[0-9]{2}$') { return $null }
        $date = New-Object DateTime
        if (-not [DateTime]::TryParseExact($Text, 'yyyy-MM-dd', $Invariant, [System.Globalization.DateTimeStyles]::None, [ref]$date)) { return $null }
        return [int]($date - $Epoch).TotalDays
    }

    function Format-Day([int]$Day) { return $Epoch.AddDays($Day).ToString('yyyy-MM-dd', $Invariant) }

    function Test-Version([string]$Text) { return $Text -cmatch '^[0-9]{1,9}\.[0-9]{1,9}\.[0-9]{1,9}$' }

    function Test-Older([string]$A, [string]$B) { # is version A older than version B?
        $left = $A.Split([char]46)
        $right = $B.Split([char]46)
        for ($i = 0; $i -lt 3; $i++) {
            $l = [long]::Parse($left[$i], $Invariant)
            $r = [long]::Parse($right[$i], $Invariant)
            if ($l -lt $r) { return $true }
            if ($l -gt $r) { return $false }
        }
        return $false
    }

    function Test-Release([string]$List) { # returns 1 when a required update is overdue, else 0
        $installed = $State.Version
        if ($List.Length -eq 0) {
            $url = "https://github.com/$RepoSlug/releases/latest/download/releases.tsv"
            $List = $State.Work + '/releases.tsv'
            Enable-Tls12
            try {
                Invoke-WebRequest -UseBasicParsing -TimeoutSec 30 -Uri $url -OutFile (Resolve-Full $List)
            }
            catch {
                Write-Note "warning: could not check for a newer release: could not download $url"
                return 0
            }
        }
        try {
            if (-not (Test-FileFollowed $List -Optional)) { throw 'not a file' }
            $text = Read-Text $List
        }
        catch {
            Write-Note "warning: could not check for a newer release: could not read $List"
            return 0
        }
        $today = [int]([DateTime]::UtcNow.Date - $Epoch).TotalDays
        $format = ''
        $latest = ''
        $bad = $false
        $released = $null
        $enforced = $null
        $pilot = $null
        $nextPilot = $null
        $next = $null
        $newest = '0.0.0'
        foreach ($line in (Split-Line $text)) {
            $row = $line.Split([char]9)
            $kind = $row[0]
            if ($kind -ceq 'format') { if ($row.Length -eq 2) { $format = $row[1] } else { $bad = $true } }
            elseif ($kind -ceq 'latest') { if ($row.Length -eq 2) { $latest = $row[1] } else { $bad = $true } }
            elseif ($kind -ceq 'release') {
                if ($row.Length -ne 5) { $bad = $true; continue }
                $version = $row[1]
                $day = Get-Day $row[2]
                $grace = $row[3]
                $reason = $row[4]
                $mandatory = $grace -cne '-'
                if (-not (Test-Version $version) -or $null -eq $day -or
                    (-not $mandatory -and $reason -cne '-') -or
                    ($mandatory -and ($grace -cnotmatch '^[0-9]{1,4}$' -or $reason.Length -eq 0 -or $reason -ceq '-'))) {
                    $bad = $true
                    continue
                }
                if ([string]::Equals($version, $installed)) { $released = $day }
                if (Test-Older $newest $version) { $newest = $version }
                if ($mandatory -and (Test-Version $installed) -and (Test-Older $installed $version)) {
                    $due = $day + [int]::Parse($grace, $Invariant)
                    $required = @{ Version = $version; Due = $due; Reason = $reason }
                    $isPilot = [long]::Parse($version.Split([char]46)[0], $Invariant) -eq 0
                    if ($due -gt $today -and $isPilot) {
                        if ($null -eq $nextPilot -or $due -lt $nextPilot.Due) { $nextPilot = $required }
                    }
                    elseif ($due -gt $today) {
                        if ($null -eq $next -or $due -lt $next.Due) { $next = $required }
                    }
                    elseif ($isPilot) {
                        if ($null -eq $pilot -or $due -lt $pilot.Due) { $pilot = $required }
                    }
                    elseif ($null -eq $enforced -or $due -lt $enforced.Due) {
                        $enforced = $required
                    }
                }
            }
        }
        # A release newer than the latest one cannot be updated to.
        if ($format -cne '1' -or $bad -or -not (Test-Version $latest) -or -not (Test-Version $installed) -or (Test-Older $latest $newest)) {
            Write-Note 'warning: could not check for a newer release: the release list is not in a form this version understands'
            return 0
        }
        if ([string]::Equals($installed, $latest)) {
            Write-Note "version $installed is the latest release"
            return 0
        }
        if (Test-Older $latest $installed) {
            Write-Note "version $installed is newer than the latest release, $latest"
            return 0
        }
        if ($null -ne $released) {
            Write-Note "warning: version $installed is behind the latest release, $latest; it was released $($today - $released) day(s) ago"
        }
        else {
            Write-Note "warning: version $installed is behind the latest release, $latest"
        }
        $code = 0
        if ($null -ne $enforced) {
            Write-Note ("error: version $($enforced.Version) or later has been required since $(Format-Day $enforced.Due): " + (Get-Display $enforced.Reason))
            $code = 1
        }
        else {
            if ($null -ne $pilot) {
                Write-Note ("warning: version $($pilot.Version) or later has been required since $(Format-Day $pilot.Due): " + (Get-Display $pilot.Reason))
            }
            if ($null -ne $nextPilot) {
                Write-Note ("warning: version $($nextPilot.Version) or later is required from $(Format-Day $nextPilot.Due): " + (Get-Display $nextPilot.Reason))
            }
            if ($null -ne $pilot -or $null -ne $nextPilot) {
                Write-Note 'warning: before version 1.0.0 of the guidelines this is a warning; from 1.0.0 on, check fails'
            }
            if ($null -ne $next) {
                Write-Note ("warning: version $($next.Version) or later is required from $(Format-Day $next.Due): " + (Get-Display $next.Reason))
            }
        }
        Write-Note "update with: $RunSh update (PowerShell: $RunPs update)"
        return $code
    }

    # --- pre-push hook -------------------------------------------------------

    function Invoke-Program([string]$Name, [string[]]$Arguments, [hashtable]$Variables) {
        # What the program prints, less the line ending it adds; $null when it fails. Read as UTF-8
        # in full, as Bash does: the console encoding and a split into lines would change paths
        # outside ASCII or with a line break in them.
        $command = @(Get-Command $Name -CommandType Application -ErrorAction SilentlyContinue)
        if ($command.Count -eq 0) { return $null }
        $start = New-Object System.Diagnostics.ProcessStartInfo
        $start.FileName = $command[0].Path
        # .NET Framework, as in Windows PowerShell, has no ArgumentList; it is only given git's own words.
        if ($null -ne $start.PSObject.Properties['ArgumentList']) { foreach ($word in $Arguments) { $start.ArgumentList.Add($word) } }
        else { $start.Arguments = $Arguments -join ' ' }
        $start.WorkingDirectory = $Root
        $start.UseShellExecute = $false
        $start.CreateNoWindow = $true
        $start.RedirectStandardOutput = $true
        $start.RedirectStandardError = $true
        $start.StandardOutputEncoding = New-Object System.Text.UTF8Encoding $false
        if ($null -ne $Variables) {
            foreach ($key in $Variables.Keys) { $start.EnvironmentVariables[$key] = $Variables[$key] }
        }
        try {
            $process = [System.Diagnostics.Process]::Start($start)
            try {
                $errors = $process.StandardError.ReadToEndAsync()
                $text = $process.StandardOutput.ReadToEnd()
                [void]$errors.Wait(60000)
                $process.WaitForExit()
                $failed = $process.ExitCode -ne 0
            }
            finally {
                $process.Dispose()
            }
        }
        catch {
            return $null
        }
        if ($failed) { return $null }
        if ($text.Length -gt 0 -and $text[$text.Length - 1] -eq [char]10) { $text = $text.Substring(0, $text.Length - 1) }
        return $text
    }

    function Resolve-Folder([string]$Path, [switch]$Create) { # the folder as Git and Bash reach it; $null when it is not there
        # Outside Windows a link is followed before the .. after it, as the system does; sh
        # works that out. The folder goes in a variable, so it needs no quoting.
        if ($OnWindows) {
            $full = Resolve-Full $Path
            if ($Create) { [void][System.IO.Directory]::CreateDirectory($full) }
            elseif (-not [System.IO.Directory]::Exists($full)) { return $null }
            return $full
        }
        $script = 'CDPATH= cd -P -- "$AIG_FOLDER" && pwd -P'
        if ($Create) { $script = 'mkdir -p -- "$AIG_FOLDER" && ' + $script }
        $found = Invoke-Program 'sh' @('-c', $script) @{ AIG_FOLDER = $Path }
        if ($null -eq $found -or $found.Length -eq 0) { return $null }
        return $found
    }

    function Format-Hook([string]$Prefix) { # the hook, with LF line endings, as bytes in text
        $lines = New-Object 'System.Collections.Generic.List[string]'
        $lines.Add('#!/bin/sh')
        $lines.Add($HookMark)
        $lines.Add("# Remove it with: $RunSh hook --remove (PowerShell: $RunPs hook --remove)")
        $lines.Add('# Skip it once with: git push --no-verify')
        # Git runs a hook in the top folder of the working tree. The ./ keeps cd from reading the
        # folder as an option or looking for it in CDPATH.
        if ($Prefix.Length -gt 0) {
            $quoted = $Prefix.Replace("'", "'\''")
            $lines.Add("cd './" + $Bytes.GetString([System.Text.Encoding]::UTF8.GetBytes($quoted)) + "' || exit 1")
        }
        $lines.Add("exec bash $Target/ai-guidelines.sh check")
        return ($lines -join $Lf) + $Lf
    }

    function Test-OurHook([string]$Path) { # did AI Guidelines write the hook? A link is never ours.
        $info = New-Object System.IO.FileInfo (Resolve-Full $Path)
        if ($info.Attributes -ne -1 -and ($info.Attributes -band [System.IO.FileAttributes]::ReparsePoint) -ne 0) { return $false }
        if (-not (Test-FileFollowed $Path -Optional)) { return $false }
        try {
            $lines = Split-Line (Read-Text $Path)
        }
        catch {
            return $false
        }
        if ($lines.Count -lt 2 -or ($lines -join $Lf).IndexOf([char]0) -ge 0) { return $false }
        $second = $lines[1]
        if ($second.Length -gt 0 -and $second[$second.Length - 1] -eq [char]13) { $second = $second.Substring(0, $second.Length - 1) }
        return [string]::Equals($second, $HookMark)
    }

    function Test-Entry([string]$Path) { # does anything exist there, a broken link included?
        $full = Resolve-Full $Path
        if ([System.IO.File]::Exists($full) -or [System.IO.Directory]::Exists($full)) { return $true }
        $info = New-Object System.IO.FileInfo $full
        return $info.Directory.Exists -and @($info.Directory.GetFileSystemInfos() | Where-Object { [string]::Equals($_.Name, $info.Name) }).Count -gt 0
    }

    function Invoke-Hook([object[]]$Arguments) {
        $remove = $false
        foreach ($argument in $Arguments) {
            $option = [string]$argument
            if ($option.Length -gt 1 -and $option[0] -eq [char]45 -and $option.TrimStart([char]45).ToLowerInvariant() -ceq 'remove') { $remove = $true }
            else { Exit-Failure "unknown option $option for hook" }
        }
        if ($null -eq (Get-Command git -CommandType Application -ErrorAction SilentlyContinue)) { Exit-Failure 'git is needed and is not on the path' }
        if (-not (Test-File $Config)) { Exit-Failure "$Config not found; run the installer first" }
        $path = Invoke-Program 'git' @('rev-parse', '--git-path', 'hooks/pre-push') $null
        if ($null -eq $path) { Exit-Failure 'this project is not in a Git repository' }
        $prefix = Invoke-Program 'git' @('rev-parse', '--show-prefix') $null
        if ($null -eq $prefix) { Exit-Failure 'this project is not in a Git repository' }
        if ($prefix.Length -gt 0 -and $prefix[$prefix.Length - 1] -eq [char]47) { $prefix = $prefix.Substring(0, $prefix.Length - 1) }
        # The folder is resolved and the hook's name added to it, so a link at the hook is seen as one.
        $cut = $path.LastIndexOf([char]47)
        # The folder keeps its trailing /, so cd does not take a folder named - for the previous one.
        $folderPath = '.'
        if ($cut -ge 0) { $folderPath = $path.Substring(0, $cut + 1) }
        $name = $path.Substring($cut + 1)
        $folder = Resolve-Folder $folderPath
        $full = $null
        $exists = $false
        if ($null -ne $folder) {
            $full = [System.IO.Path]::Combine($folder, $name)
            $exists = Test-Entry $full
        }
        if ($remove) {
            if (-not $exists) {
                Write-Note 'there is no pre-push hook to remove'
            }
            elseif (Test-OurHook $full) {
                [System.IO.File]::Delete($full)
                Write-Note "removed the pre-push hook $path"
            }
            else {
                Exit-Failure "$path was not written by AI Guidelines; it is left as it is"
            }
            return
        }
        $foreign = "$path exists and was not written by AI Guidelines; call $RunSh check from it, or remove it first"
        if ($exists -and -not (Test-OurHook $full)) { Exit-Failure $foreign }
        $folder = $null
        try {
            $folder = Resolve-Folder $folderPath -Create
        }
        catch {
            $folder = $null
        }
        if ($null -eq $folder) { Exit-Failure "could not write the pre-push hook $path" }
        $full = [System.IO.Path]::Combine($folder, $name)
        $staged = $null
        $written = $false
        try {
            # A new file with a name nobody can guess, so no link or file put there beforehand is written to.
            $candidate = [System.IO.Path]::Combine($folder, 'pre-push.' + [System.IO.Path]::GetRandomFileName().Replace('.', '').Substring(0, 6))
            $data = $Bytes.GetBytes((Format-Hook $prefix))
            $stream = New-Object System.IO.FileStream $candidate, ([System.IO.FileMode]::CreateNew), ([System.IO.FileAccess]::Write)
            $staged = $candidate
            try {
                $stream.Write($data, 0, $data.Length)
            }
            finally {
                $stream.Dispose()
            }
            $written = $true
            if (-not $OnWindows) {
                & chmod 755 -- $staged | Out-Null
                $written = $LASTEXITCODE -eq 0
            }
        }
        catch {
            $written = $false
        }
        $outcome = 'failed'
        if ($written) {
            # Look again: the hook may have changed while the new one was staged.
            if (Test-Entry $full) {
                if (Test-OurHook $full) {
                    try {
                        [System.IO.File]::Replace($staged, $full, [NullString]::Value)
                        $outcome = 'written'
                    }
                    catch {
                        $outcome = 'failed'
                    }
                }
                else {
                    $outcome = 'foreign'
                }
            }
            else {
                try {
                    # Move fails where anything exists, so a hook that appeared meanwhile stays.
                    [System.IO.File]::Move($staged, $full)
                    $outcome = 'written'
                }
                catch {
                    if (Test-Entry $full) { $outcome = 'foreign' }
                }
            }
        }
        if ($outcome -cne 'written') {
            if ($null -ne $staged) {
                try { [System.IO.File]::Delete($staged) } catch { Write-Verbose "could not remove $staged" }
            }
            if ($outcome -ceq 'foreign') { Exit-Failure $foreign }
            Exit-Failure "could not write the pre-push hook $path"
        }
        Write-Note "wrote the pre-push hook ${path}: it runs check before every push"
        Write-Note 'skip it once with: git push --no-verify'
    }

    # --- commands ------------------------------------------------------------

    function Install-Guideline([object[]]$Arguments) {
        $from = ''
        $version = 'latest'
        $agents = New-Object 'System.Collections.Generic.List[string]'
        $i = 0
        while ($i -lt $Arguments.Length) {
            $option = [string]$Arguments[$i]
            $name = ''
            if ($option.Length -gt 1 -and $option[0] -eq [char]45) { $name = $option.TrimStart([char]45).ToLowerInvariant() }
            if (@('from', 'version', 'agents') -cnotcontains $name) {
                Exit-Failure "unknown option $option; see: install.ps1 help"
            }
            if ($i + 1 -ge $Arguments.Length) {
                if ($name -ceq 'from') { Exit-Failure '--from needs a path' }
                if ($name -ceq 'version') { Exit-Failure '--version needs a version' }
                Exit-Failure '--agents needs a list'
            }
            # PowerShell hands over an unquoted a,b as a list.
            $value = @($Arguments[$i + 1]) -join ','
            if ($name -ceq 'from') {
                $from = $value
            }
            elseif ($name -ceq 'version') {
                if ($value.Length -gt 0 -and $value[0] -ceq [char]118) { $value = $value.Substring(1) }
                $version = $value
            }
            else {
                $agents.Clear()
                foreach ($word in $value.Replace(',', ' ').Split($Space, [System.StringSplitOptions]::RemoveEmptyEntries)) { $agents.Add($word) }
            }
            $i += 2
        }
        Find-Payload $from $version

        $configured = Test-File $Config
        if ($configured) {
            Read-Config
            if ($agents.Count -gt 0) { Write-Note "--agents is ignored because $Config exists; edit that file to change agents" }
            foreach ($id in (Find-Technology)) {
                if (-not $State.Languages.Contains($id) -and -not $State.Frameworks.Contains($id)) {
                    Write-Note "note: $id was detected in this project but is not listed in $Config"
                }
            }
        }
        else {
            foreach ($id in (Find-Technology)) {
                if ((Get-FileField $id 2) -ceq 'language') { $State.Languages.Add($id) } else { $State.Frameworks.Add($id) }
            }
            if ($agents.Count -eq 0 -and ((Test-File 'CLAUDE.md') -or (Test-Directory '.claude'))) { $agents.Add('claude') }
            $State.Agents = $agents
            $State.Overrides.Clear()
        }

        Select-RuleFile
        Assert-Agent
        Assert-Override
        if (-not $configured) {
            # Record what the choices build on as well, so the file shows everything that is installed.
            foreach ($id in $State.Selected) {
                if ((Get-FileField $id 2) -ceq 'language' -and -not $State.Languages.Contains($id)) { $State.Languages.Add($id) }
            }
            Write-Config
        }
        Copy-Release
        $State.Source = "$Target/release"
        Write-AgentFile
        Write-Lock
        Write-Summary
    }

    function Invoke-Apply([object[]]$Arguments) {
        if ($Arguments.Length -gt 0) { Exit-Failure 'apply takes no options' }
        if (-not (Test-File $Config)) { Exit-Failure "$Config not found; run the installer first" }
        $State.Source = "$Target/release"
        Read-Source
        Read-Config
        Select-RuleFile
        foreach ($id in $State.Selected) {
            if (-not (Test-File ("$Target/rules/" + (Get-FileField $id 3)))) {
                Exit-Failure "$id is listed in $Config but its rules are not installed; run the installer to fetch them"
            }
        }
        Assert-Agent
        Assert-Override
        Write-AgentFile
        Write-Summary
    }

    function Invoke-Check([object[]]$Arguments) {
        $releases = ''
        $i = 0
        while ($i -lt $Arguments.Length) {
            $option = [string]$Arguments[$i]
            $name = ''
            if ($option.Length -gt 1 -and $option[0] -eq [char]45) { $name = $option.TrimStart([char]45).ToLowerInvariant() }
            if ($name -cne 'releases') { Exit-Failure "unknown option $option for check" }
            if ($i + 1 -ge $Arguments.Length) { Exit-Failure '--releases needs a path' }
            $releases = [string]$Arguments[$i + 1]
            $i += 2
        }
        # Outside Windows, check asks find which files are regular before it reads them.
        if (-not $OnWindows -and $null -eq (Get-Command find -CommandType Application -ErrorAction SilentlyContinue)) {
            Exit-Failure 'find is needed and is not on the path'
        }
        if (-not (Test-FileFollowed $Config)) {
            $lock = New-Object System.IO.FileInfo (Resolve-Full "$Target/lock.json")
            if ($lock.Exists -or (Test-Directory "$Target/release") -or (Test-File "$Target/release")) {
                Exit-Invalid "$Config is missing; restore it, or run the installer to write a new one"
            }
            Exit-Failure "$Config not found; run the installer first"
        }
        $State.Work = [System.IO.Path]::Combine([System.IO.Path]::GetTempPath(), 'ai-guidelines-' + [System.Guid]::NewGuid().ToString('N'))
        [void][System.IO.Directory]::CreateDirectory($State.Work)
        $State.Source = "$Target/release"
        $State.Problems = 0
        Test-InstalledFile
        $missing = $false
        foreach ($name in @('VERSION', 'COMMIT', 'router.md', 'files.tsv', 'detect.tsv', 'rules.tsv')) {
            if (-not (Test-Regular "$Target/release/$name")) {
                $missing = $true
                # Without lock.json, Test-InstalledFile could not report it.
                if (-not (Test-Regular "$Target/lock.json")) {
                    Write-Note "$Target/release/$name is missing"
                    $State.Problems++
                }
            }
        }
        if ($missing) { Exit-Invalid "check failed: $($State.Problems) problem(s) in the installation" }
        Read-Source
        Read-Config
        Select-RuleFile
        Assert-Agent
        Test-Override
        Test-Block
        $overdue = Test-Release $releases
        if ($State.Problems -gt 0) { Exit-Invalid "check failed: $($State.Problems) problem(s) in the installation" }
        if ($overdue -ne 0) { Exit-Failure 'check failed: a required update is overdue' }
        Write-Note 'check passed'
    }

    function Get-InstalledVersion { # the version installed now, from release/VERSION or else lock.json
        # A file that cannot be read, or holds no valid version, is passed over.
        if (Test-FileFollowed "$Target/release/VERSION" -Optional) {
            try {
                $lines = Split-Line (Read-Text "$Target/release/VERSION")
                if ($lines.Count -gt 0 -and (Test-Version $lines[0].TrimEnd([char]13))) { return $lines[0].TrimEnd([char]13) }
            }
            catch {
                Write-Verbose 'release/VERSION cannot be read'
            }
        }
        if (Test-FileFollowed "$Target/lock.json" -Optional) {
            try {
                foreach ($raw in (Split-Line (Read-Text "$Target/lock.json"))) {
                    if ($raw.TrimEnd([char]13) -cmatch '^  "version": "([^"]*)",?$' -and (Test-Version $Matches[1])) { return $Matches[1] }
                }
            }
            catch {
                Write-Verbose 'lock.json cannot be read'
            }
        }
        return ''
    }

    function Invoke-Update([object[]]$Arguments) {
        $i = 0
        while ($i -lt $Arguments.Length) {
            $option = [string]$Arguments[$i]
            $name = ''
            if ($option.Length -gt 1 -and $option[0] -eq [char]45) { $name = $option.TrimStart([char]45).ToLowerInvariant() }
            if ($name -ceq 'agents') { Exit-Failure "update keeps the agents in $Config; edit that file to change them" }
            if ($name -cne 'from' -and $name -cne 'version') { Exit-Failure "unknown option $option for update" }
            if ($i + 1 -ge $Arguments.Length) { Exit-Failure "--$name needs a value" }
            $i += 2
        }
        # Detection needs find, and so does telling a named pipe from a file outside Windows.
        if (-not $OnWindows -and $null -eq (Get-Command find -CommandType Application -ErrorAction SilentlyContinue)) {
            Exit-Failure 'find is needed and is not on the path'
        }
        if (-not (Test-FileFollowed $Config)) { Exit-Failure "$Config not found; run the installer first" }
        $previous = Get-InstalledVersion
        Install-Guideline $Arguments
        if ($previous.Length -eq 0) { return }
        if ([string]::Equals($previous, $State.Version)) {
            Write-Note "version $($State.Version) was installed already"
        }
        else {
            Write-Note ('updated from version ' + (Get-Display $previous) + " to $($State.Version)")
        }
    }

    function Invoke-Main([object[]]$Arguments) {
        $command = 'install'
        $rest = $Arguments
        if ($Arguments.Length -gt 0) {
            $first = [string]$Arguments[0]
            if ($first -ceq 'install' -or $first -ceq 'update' -or $first -ceq 'apply' -or $first -ceq 'check' -or $first -ceq 'hook') {
                $command = $first
                $rest = @($Arguments | Select-Object -Skip 1)
            }
            elseif (@('help', '-h', '--help', '-help', '-?', '/?') -contains $first) {
                Show-Usage
                return
            }
            elseif ($first.Length -eq 0 -or $first[0] -ne [char]45) {
                Exit-Failure "unknown command $first; see: install.ps1 help"
            }
        }
        if ($command -ceq 'apply') { Invoke-Apply $rest }
        elseif ($command -ceq 'check') { Invoke-Check $rest }
        elseif ($command -ceq 'update') { Invoke-Update $rest }
        elseif ($command -ceq 'hook') { Invoke-Hook $rest }
        else { Install-Guideline $rest }
    }

    try {
        Invoke-Main @($args)
    }
    catch {
        if ($State.Code -eq 0) {
            # Not a problem the installer reported itself, so say where it happened.
            $State.Code = 1
            Write-Note ('unexpected error: ' + $_.Exception.Message)
            Write-Note $_.ScriptStackTrace
        }
    }
    finally {
        if ($State.Work.Length -gt 0 -and [System.IO.Directory]::Exists($State.Work)) {
            try {
                [System.IO.Directory]::Delete($State.Work, $true)
            }
            catch {
                Write-Note "could not remove the temporary directory $($State.Work)"
            }
        }
    }
    if ($State.Code -ne 0) {
        # Run as a file, the installer sets the exit code. Run through iex, an exit would close the
        # session of the user, so it raises an error instead.
        if ($PSCommandPath) { exit $State.Code }
        throw "ai-guidelines: failed (exit code $($State.Code))"
    }
} @args

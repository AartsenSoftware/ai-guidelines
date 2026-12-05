# AI Guidelines installer for PowerShell: Windows PowerShell 5.1 and PowerShell 7.
#
# Run from the root of a project:
#
#   install.ps1 [install] [--version X.Y.Z] [--from PATH] [--agents LIST]
#       Install or update the guidelines. Downloads the release unless --from
#       names a release directory or archive on disk.
#
#   .ai-guidelines/ai-guidelines.ps1 apply
#       Re-apply .ai-guidelines/config.yml after editing it. Works offline.
#
# The options can also be written as -Version, -From and -Agents.
# Exit codes: 0 done, 1 failure, 2 invalid configuration or override.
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
            '      Install or update the guidelines. Downloads the release unless --from'
            '      names a release directory or archive on disk.'
            ''
            '  .ai-guidelines/ai-guidelines.ps1 apply'
            '      Re-apply .ai-guidelines/config.yml after editing it. Works offline.'
            ''
            'The options can also be written as -Version, -From and -Agents.'
            'Exit codes: 0 done, 1 failure, 2 invalid configuration or override.'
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
            try {
                # Windows PowerShell does not offer TLS 1.2 by default; GitHub requires it.
                [System.Net.ServicePointManager]::SecurityProtocol = [System.Net.ServicePointManager]::SecurityProtocol -bor [System.Net.SecurityProtocolType]::Tls12
            }
            catch {
                Write-Note 'could not switch on TLS 1.2; the download may fail'
            }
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

    function Assert-Override {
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
        if ($problems -gt 0) {
            Exit-Invalid "$problems problem(s) in the overrides; nothing was changed"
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

    function Invoke-Main([object[]]$Arguments) {
        $command = 'install'
        $rest = $Arguments
        if ($Arguments.Length -gt 0) {
            $first = [string]$Arguments[0]
            if ($first -ceq 'install' -or $first -ceq 'apply') {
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
        if ($command -ceq 'apply') { Invoke-Apply $rest } else { Install-Guideline $rest }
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

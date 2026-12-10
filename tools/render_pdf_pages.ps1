param(
    [Parameter(Mandatory = $true)][string]$PdfPath,
    [Parameter(Mandatory = $true)][string]$OutputDirectory,
    [int]$RenderWidth = 1240
)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime

$operationTask = [System.WindowsRuntimeSystemExtensions].GetMethods() |
    Where-Object {
        $_.Name -eq 'AsTask' -and
        $_.GetParameters().Count -eq 1 -and
        $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
    } |
    Select-Object -First 1
$actionTask = [System.WindowsRuntimeSystemExtensions].GetMethods() |
    Where-Object {
        $_.Name -eq 'AsTask' -and
        $_.GetParameters().Count -eq 1 -and
        $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncAction'
    } |
    Select-Object -First 1

[Windows.Data.Pdf.PdfDocument, Windows.Data.Pdf, ContentType = WindowsRuntime] | Out-Null
[Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime] | Out-Null
[Windows.Storage.StorageFolder, Windows.Storage, ContentType = WindowsRuntime] | Out-Null

New-Item -ItemType Directory -Force -Path $OutputDirectory | Out-Null

function Await-Operation {
    param($Operation, [Type]$ResultType)
    $task = $operationTask.MakeGenericMethod($ResultType).Invoke($null, @($Operation))
    $task.Wait()
    return $task.Result
}

function Await-Action {
    param($Action)
    $task = $actionTask.Invoke($null, @($Action))
    $task.Wait()
}

$pdfFile = Await-Operation (
    [Windows.Storage.StorageFile]::GetFileFromPathAsync((Resolve-Path $PdfPath).Path)
) ([Windows.Storage.StorageFile])
$document = Await-Operation (
    [Windows.Data.Pdf.PdfDocument]::LoadFromFileAsync($pdfFile)
) ([Windows.Data.Pdf.PdfDocument])
$folder = Await-Operation (
    [Windows.Storage.StorageFolder]::GetFolderFromPathAsync(
        (Resolve-Path $OutputDirectory).Path
    )
) ([Windows.Storage.StorageFolder])

for ($index = 0; $index -lt $document.PageCount; $index++) {
    $page = $document.GetPage($index)
    $name = 'page-{0}.png' -f ($index + 1)
    $output = Await-Operation (
        $folder.CreateFileAsync($name, [Windows.Storage.CreationCollisionOption]::ReplaceExisting)
    ) ([Windows.Storage.StorageFile])
    $stream = Await-Operation (
        $output.OpenAsync([Windows.Storage.FileAccessMode]::ReadWrite)
    ) ([Windows.Storage.Streams.IRandomAccessStream])
    $options = [Windows.Data.Pdf.PdfPageRenderOptions]::new()
    $options.DestinationWidth = $RenderWidth
    Await-Action ($page.RenderToStreamAsync($stream, $options))
    $stream.Dispose()
    Write-Output "rendered $name"
}

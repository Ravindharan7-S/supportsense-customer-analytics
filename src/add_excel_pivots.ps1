<#
.SYNOPSIS
    Adds native Microsoft Excel PivotTables and Slicers to SupportSense_Executive_Dashboard.xlsx.
.DESCRIPTION
    Uses Excel COM automation (Windows + Microsoft Excel) to create a `Pivot_Analysis`
    worksheet backed by `Tickets_Data` (`tbl_Tickets`), including interactive PivotTables
    and Slicers for Category, Priority, and Channel.
#>
param(
    [Parameter(Mandatory = $true)]
    [string]$WorkbookPath
)

$ErrorActionPreference = 'Stop'
$resolvedPath = (Resolve-Path $WorkbookPath).Path

$excel = $null
$wb = $null

try {
    $excel = New-Object -ComObject Excel.Application
    $excel.Visible = $false
    $excel.DisplayAlerts = $false

    $wb = $excel.Workbooks.Open($resolvedPath)

    # Remove existing Pivot_Analysis sheet if re-running
    foreach ($sheet in @($wb.Sheets)) {
        if ($sheet.Name -eq 'Pivot_Analysis') {
            $sheet.Delete()
            break
        }
    }

    $dataSheet = $wb.Sheets.Item('Tickets_Data')
    $lastRow = $dataSheet.UsedRange.Rows.Count
    $sourceRange = $dataSheet.Range("A1:X$lastRow")

    # Add Pivot_Analysis right after Executive_Dashboard
    $execSheet = $wb.Sheets.Item('Executive_Dashboard')
    $pivotSheet = $wb.Sheets.Add([System.Reflection.Missing]::Value, $execSheet)
    $pivotSheet.Name = 'Pivot_Analysis'
    $pivotSheet.Cells.Item(1, 1).Value2 = 'SupportSense – Interactive PivotTable Analysis'
    $pivotSheet.Cells.Item(1, 1).Font.Size = 15
    $pivotSheet.Cells.Item(1, 1).Font.Bold = $true
    $pivotSheet.Cells.Item(1, 1).Font.Color = 0x5D361B
    $pivotSheet.Cells.Item(2, 1).Value2 = 'Use the slicers on the right (or PivotTable filters) to slice all PivotTables interactively.'
    $pivotSheet.Cells.Item(2, 1).Font.Italic = $true

    # Create PivotCache from Tickets_Data
    $xlDatabase = 1
    $xlRowField = 1
    $xlColumnField = 2
    $xlDataField = 4
    $xlCount = -4112
    $xlAverage = -4106

    $pivotCache = $wb.PivotCaches().Create($xlDatabase, $sourceRange)

    # PivotTable 1: Complaint Category x Priority Ticket Counts
    $pt1 = $pivotCache.CreatePivotTable($pivotSheet.Range('A4'), 'pt_Category_Priority')
    $pt1.PivotFields('category').Orientation = $xlRowField
    $pt1.PivotFields('priority').Orientation = $xlColumnField
    $df1 = $pt1.AddDataField($pt1.PivotFields('ticket_id'), 'Ticket Count', $xlCount)
    $df1.NumberFormat = '#,##0'
    $pt1.TableStyle2 = 'PivotStyleMedium2'

    # PivotTable 2: SLA Breached x Category (Ticket Count & Avg Resolution Hours)
    $pt2 = $pivotCache.CreatePivotTable($pivotSheet.Range('A15'), 'pt_Category_SLA')
    $pt2.PivotFields('category').Orientation = $xlRowField
    $pt2.PivotFields('sla_breached').Orientation = $xlColumnField
    $df2 = $pt2.AddDataField($pt2.PivotFields('ticket_id'), 'Tickets', $xlCount)
    $df2.NumberFormat = '#,##0'
    $pt2.TableStyle2 = 'PivotStyleMedium9'

    # PivotTable 3: Support Channel Summary (Count, Avg First Response, Avg CSAT)
    $pt3 = $pivotCache.CreatePivotTable($pivotSheet.Range('A26'), 'pt_Channel_KPIs')
    $pt3.PivotFields('channel').Orientation = $xlRowField
    $df3a = $pt3.AddDataField($pt3.PivotFields('ticket_id'), 'Total Tickets', $xlCount)
    $df3a.NumberFormat = '#,##0'
    $df3b = $pt3.AddDataField($pt3.PivotFields('first_response_minutes'), 'Avg First Resp (min)', $xlAverage)
    $df3b.NumberFormat = '0.0'
    $df3c = $pt3.AddDataField($pt3.PivotFields('satisfaction_rating'), 'Avg CSAT', $xlAverage)
    $df3c.NumberFormat = '0.00'
    $pt3.TableStyle2 = 'PivotStyleMedium6'

    # Add interactive Slicers linked to all 3 PivotTables
    try {
        foreach ($fieldName in @(@('category', 360, 50), @('priority', 530, 50), @('channel', 360, 240))) {
            $colName = $fieldName[0]
            $leftPos = $fieldName[1]
            $topPos = $fieldName[2]
            $sc = $wb.SlicerCaches.Add2($pt1, $colName)
            $sc.PivotTables.AddPivotTable($pt2)
            $sc.PivotTables.AddPivotTable($pt3)
            $null = $sc.Slicers.Add($pivotSheet, [System.Reflection.Missing]::Value, $colName, $colName, $topPos, $leftPos, 155, 175)
        }
    } catch {
        Write-Warning "Slicer creation skipped: $_"
    }

    $pivotSheet.Columns.AutoFit() | Out-Null
    $wb.RefreshAll()
    $excel.CalculateFull()
    $execSheet.Activate()
    $wb.Save()
    $wb.Close($false)
    Write-Output "PivotTables added successfully to $resolvedPath"
}
finally {
    if ($excel) {
        $excel.Quit()
        [System.Runtime.InteropServices.Marshal]::ReleaseComObject($excel) | Out-Null
    }
}

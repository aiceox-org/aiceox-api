/**
 * AICEO X — Google Sheet 對話記錄 Webhook
 * 
 * 使用方式：
 * 1. 建立一個新的 Google Sheet
 * 2. 點 Extensions → Apps Script
 * 3. 把這段程式碼貼上去（取代原本的內容）
 * 4. 點 Deploy → New deployment
 *    - Type: Web app
 *    - Execute as: Me
 *    - Who has access: Anyone
 * 5. 點 Deploy，複製產生的 URL
 * 6. 把 URL 提供給 Devin，設定到後端
 */

function doPost(e) {
  try {
    var sheet = SpreadsheetApp.getActiveSpreadsheet().getActiveSheet();
    var data = JSON.parse(e.postData.contents);
    
    // 如果是第一次（Sheet 是空的），加上標題列 + 全域黑底白字
    if (sheet.getLastRow() === 0) {
      sheet.appendRow(['時間 Timestamp', '角色 Role', '內容 Content', '語言 Lang']);
      // 整個 Sheet 設為黑底白字
      var allRange = sheet.getRange(1, 1, sheet.getMaxRows(), sheet.getMaxColumns());
      allRange.setBackground('#000000');
      allRange.setFontColor('#ffffff');
      // 格式化標題列
      var headerRange = sheet.getRange(1, 1, 1, 4);
      headerRange.setFontWeight('bold');
      headerRange.setFontColor('#22d3ee');
      sheet.setColumnWidth(1, 180);
      sheet.setColumnWidth(2, 100);
      sheet.setColumnWidth(3, 600);
      sheet.setColumnWidth(4, 80);
    }
    
    // 寫入訊息（新的在最上方，插入到標題列下方第 2 行）
    var messages = data.messages || [];
    for (var i = 0; i < messages.length; i++) {
      var msg = messages[i];
      var timestamp = msg.timestamp || new Date().toISOString();
      var role = msg.role === 'user' ? '主持人 Host' : 'AICEO X';
      var content = msg.content || '';
      var lang = data.lang || 'en';
      sheet.insertRowAfter(1);
      var newRow = sheet.getRange(2, 1, 1, 4);
      newRow.setValues([[timestamp, role, content, lang]]);
      newRow.setBackground('#000000');
      newRow.setFontColor('#ffffff');
    }
    
    return ContentService.createTextOutput(
      JSON.stringify({ status: 'ok', count: messages.length })
    ).setMimeType(ContentService.MimeType.JSON);
    
  } catch (err) {
    return ContentService.createTextOutput(
      JSON.stringify({ status: 'error', message: err.toString() })
    ).setMimeType(ContentService.MimeType.JSON);
  }
}

function doGet(e) {
  return ContentService.createTextOutput(
    JSON.stringify({ status: 'ok', service: 'AICEO X Sheet Logger' })
  ).setMimeType(ContentService.MimeType.JSON);
}

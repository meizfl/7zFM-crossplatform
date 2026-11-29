// Native shell General page; archive properties retain the original 7-Zip list.
#ifndef ZIP7_GENERAL_PROPERTIES_H
#define ZIP7_GENERAL_PROPERTIES_H
#include "../../../Windows/Control/PropertyPage.h"
#include "../../../Windows/FileFind.h"
#include "../../../Windows/FileDir.h"
#include "GeneralPropertiesRes.h"
#include "../../../Windows/Shell.h"
#include "LangUtils.h"
#include "RegistryUtils.h"

#ifdef Z7_NATIVE_POSIX
class CGeneralProperties: public NWindows::NControl::CPropertyPage
{
  NWindows::NFile::NFind::CFileInfo _info;
  bool _initializing;
  HICON _icon;
  UString _name, _directory;
  const wchar_t *Text(const wchar_t *en, const wchar_t *uk, const wchar_t *ru) const
    { return g_LangID == L"uk" ? uk : g_LangID == L"ru" ? ru : en; }
  void SetTime(unsigned id, const FILETIME &time)
  {
    wchar_t value[64];
    if (ConvertUtcFileTimeToString(time, value)) SetItemText(id, value);
  }
public:
  CGeneralProperties(): _initializing(true), _icon(NULL) {}
  ~CGeneralProperties() { if (_icon) DestroyIcon(_icon); }
  UString Path;
  bool OnInit() Z7_override
  {
    _initializing = true;
    _info.Find(us2fs(Path));
    int slash = Path.ReverseFind(L'/');
    _directory = slash >= 0 ? Path.Left(slash + 1) : UString();
    _name = slash >= 0 ? Path.Ptr(slash + 1) : Path.Ptr();
    SHFILEINFOW iconInfo; ZeroMemory(&iconInfo,sizeof(iconInfo));
    if (SHGetFileInfoW(Path,0,&iconInfo,sizeof(iconInfo),SHGFI_ICON|SHGFI_LARGEICON))
    { _icon=iconInfo.hIcon; SendItemMessage(39013,STM_SETICON,(WPARAM)_icon,0); }
    SetItemText(IDE_GP_NAME, _name);
    SetItemText(IDT_GP_LOCATION, _directory);
    UString type;
    int dot = _name.ReverseFind(L'.');
    if (_info.IsDir()) type = Text(L"File folder", L"Папка", L"Папка");
    else { if (dot >= 0) { type = _name.Ptr(dot + 1); type += L" "; } type += Text(L"file", L"файл", L"файл"); }
    SetItemText(IDT_GP_TYPE, type);
    UString size;
    if (_info.IsDir()) size = L"—";
    else
    {
      if (_info.Size >= (1u << 20))
      {
        size.Add_UInt64(_info.Size / (1u << 20)); size += L".";
        unsigned fraction = (unsigned)((_info.Size % (1u << 20)) * 100 / (1u << 20));
        if (fraction < 10) size += L"0";
        size.Add_UInt32(fraction); size += L" MB (";
      }
      size += NumberToString(_info.Size); size += Text(L" bytes", L" байт", L" байт");
      if (_info.Size >= (1u << 20)) size += L")";
    }
    SetItemText(IDT_GP_SIZE, size);
    SetTime(IDT_GP_CREATED, _info.CTime); SetTime(IDT_GP_MODIFIED, _info.MTime); SetTime(IDT_GP_ACCESSED, _info.ATime);
    const wchar_t *en[]={L"File type:",L"Opens with:",L"Location:",L"Size:",L"Created:",L"Modified:",L"Accessed:",L"Attributes:"};
    const wchar_t *uk[]={L"Тип файлу:",L"Відкрити за:",L"Розміщення:",L"Розмір:",L"Дата створення:",L"Остання зміна:",L"Останній доступ:",L"Властивості:"};
    const wchar_t *ru[]={L"Тип файла:",L"Приложение:",L"Расположение:",L"Размер:",L"Создан:",L"Изменён:",L"Открыт:",L"Атрибуты:"};
    for (unsigned i=0;i<8;i++) SetItemText(39020+i,Text(en[i],uk[i],ru[i]));
    SetItemText(IDT_GP_OPENS, Text(L"System association",L"Системна асоціація",L"Системная ассоциация"));
    SetItemText(IDB_GP_CHANGE, Text(L"Change...",L"Змінити...",L"Изменить..."));
    SetItemText(IDX_GP_READONLY,Text(L"Read-only",L"Лише для читання",L"Только чтение"));
    SetItemText(IDX_GP_HIDDEN,Text(L"Hidden",L"Прихований",L"Скрытый"));
    SetItemText(IDX_GP_ARCHIVE,Text(L"Archive",L"Архівний",L"Архивный"));
    CheckButton(IDX_GP_READONLY,_info.IsReadOnly()); CheckButton(IDX_GP_HIDDEN,_name[0] == L'.'); CheckButton(IDX_GP_ARCHIVE,_info.IsArchived());
    // These Windows flags have no corresponding persistent POSIX attribute.
    EnableItem(IDX_GP_READONLY,!_info.IsDir() && !_info.HasReparsePoint());
    if (_info.HasReparsePoint()) EnableItem(IDE_GP_NAME,false);
    _initializing=false;
    return true;
  }
  bool OnCommand(unsigned code,unsigned id,LPARAM param) Z7_override
  {
    if (!_initializing && code == EN_CHANGE && id == IDE_GP_NAME) Changed();
    return CPropertyPage::OnCommand(code,id,param);
  }
  bool OnButtonClicked(unsigned id,HWND hwnd) Z7_override
  {
    if(id == IDX_GP_READONLY) { Changed(); return true; }
    return CPropertyPage::OnButtonClicked(id,hwnd);
  }
  LONG OnApply() Z7_override
  {
    UString name; GetItemText(IDE_GP_NAME,name);
    if(name.IsEmpty() || name == L"." || name == L".." || name.Find(L'/') >= 0)
    { MessageBoxW(*this,Text(L"Invalid file name",L"Некоректне ім'я файлу",L"Недопустимое имя файла"),L"7-Zip",MB_OK|MB_ICONERROR); return PSNRET_INVALID; }
    if(name != _name)
    {
      UString target = _directory; target += name;
      if (NWindows::NFile::NFind::DoesFileOrDirExist(us2fs(target)) || !NWindows::NFile::NDir::MyMoveFile(us2fs(Path),us2fs(target)))
      { MessageBoxW(*this,Text(L"Cannot rename file",L"Не вдалося перейменувати файл",L"Не удалось переименовать файл"),L"7-Zip",MB_OK|MB_ICONERROR); return PSNRET_INVALID; }
      Path=target; _name=name;
    }
    bool readonly=IsButtonCheckedBool(IDX_GP_READONLY);
    if(readonly != _info.IsReadOnly())
    {
      DWORD attributes=_info.Attrib;
      if(readonly) attributes|=FILE_ATTRIBUTE_READONLY; else attributes&=~FILE_ATTRIBUTE_READONLY;
      if(!NWindows::NFile::NDir::SetFileAttrib(us2fs(Path),attributes))
      { MessageBoxW(*this,Text(L"Cannot change attributes",L"Не вдалося змінити атрибути",L"Не удалось изменить атрибуты"),L"7-Zip",MB_OK|MB_ICONERROR); return PSNRET_INVALID; }
      _info.Attrib=attributes;
    }
    return PSNRET_NOERROR;
  }
  void Show(HWND owner)
  {
    NWindows::NFile::NFind::CFileInfo info;
    if(!info.Find(us2fs(Path))) return;
    _initializing=true;
    CObjectVector<NWindows::NControl::CPageInfo> pages;
    NWindows::NControl::CPageInfo &page=pages.AddNew(); page.Page=this; page.ID=IDD_GENERAL_PROPERTIES; page.Help=false;
    page.Title=Text(L"General",L"Загальні",L"Общие");
    UString title=Text(L"Properties: ",L"Властивості: ",L"Свойства: "); title+=fs2us(info.Name);
    NWindows::NControl::MyPropertySheet(pages,owner,title);
  }
};
#endif
#endif

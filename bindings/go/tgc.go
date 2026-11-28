// Package tgc consumes the shared manager's versioned JSON snapshot.
// It requires no Python process for subsequent in-memory filename lookups.
package tgc

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
)

const MaxSnapshotBytes = 4 * 1024 * 1024

type FontResource struct {
	Requested string  `json:"requested"`
	Effective string  `json:"effective"`
	Available bool    `json:"available"`
	Path *string      `json:"resolved_path"`
	NativeEffective string `json:"native_effective"`
	NativeCustomFontSupported bool `json:"native_custom_font_supported"`
}

type Snapshot struct {
	SchemaVersion int `json:"schema_version"`
	Palette string `json:"palette"`
	IconPack string `json:"icon_pack"`
	Font string `json:"font"`
	Colors map[string]string `json:"colors"`
	FontResource FontResource `json:"font_resource"`
	Filetypes map[string][]string `json:"filetypes"`
	Requested map[string]string `json:"requested"`
	Provenance map[string]string `json:"provenance"`
	Diagnostics []string `json:"diagnostics"`
}

func Decode(reader io.Reader) (*Snapshot,error) {
	raw,err:=io.ReadAll(io.LimitReader(reader,MaxSnapshotBytes+1))
	if err!=nil {return nil,err}
	if len(raw)>MaxSnapshotBytes {return nil,errors.New("configuration snapshot exceeds size limit")}
	var s Snapshot
	if err=json.Unmarshal(raw,&s);err!=nil {return nil,err}
	if s.SchemaVersion!=1 {return nil,fmt.Errorf("unsupported configuration snapshot schema: %d",s.SchemaVersion)}
	if s.Palette=="" || s.IconPack=="" || s.Colors==nil || s.Filetypes==nil {return nil,errors.New("incomplete configuration snapshot")}
	return &s,nil
}

func executable() (string,error) {
	if path,err:=exec.LookPath("termux-gui-config");err==nil {return path,nil}
	home,err:=os.UserHomeDir()
	if err!=nil{return "",err}
	return exec.LookPath(filepath.Join(home,".local","bin","termux-gui-config"))
}

// Resolve takes one read-only snapshot. The caller controls cancellation and
// should provide a context with a deadline for external process execution.
func Resolve(ctx context.Context,appID string) (*Snapshot,error) {
	path,err:=executable()
	if err!=nil{return nil,err}
	args:=[]string{"config","resolve","--json"}
	if appID!="" {args=append(args,"--app",appID)}
	cmd:=exec.CommandContext(ctx,path,args...)
	out:=&boundedBuffer{limit:MaxSnapshotBytes}
	diagnostic:=&boundedBuffer{limit:65536}
	cmd.Stdout=out
	cmd.Stderr=diagnostic
	if err=cmd.Run();err!=nil{return nil,fmt.Errorf("termux-gui-config: %w: %s",err,diagnostic.String())}
	return Decode(bytes.NewReader(out.Bytes()))
}

type boundedBuffer struct {
	buffer bytes.Buffer
	limit int
}
func (b *boundedBuffer) Write(p []byte)(int,error){
	if len(p)>b.limit-b.buffer.Len(){return 0,errors.New("command output exceeds size limit")}
	return b.buffer.Write(p)
}
func (b *boundedBuffer) Bytes() []byte {return b.buffer.Bytes()}
func (b *boundedBuffer) String() string {return b.buffer.String()}

// MatchesType performs a case-insensitive suffix test; this is not MIME probing.
func (s *Snapshot) MatchesType(filename,category string) bool {
	filename=strings.ToLower(filename)
	category=strings.ToLower(category)
	switch category {
	case "media":
		return s.MatchesType(filename,"image")||s.MatchesType(filename,"video")||s.MatchesType(filename,"audio")
	case "unknown":
		for name:=range s.Filetypes {
			if name!="unknown"&&name!="media"&&s.MatchesType(filename,name){return false}
		}
		return true
	}
	for _,suffix:=range s.Filetypes[category] {
		if strings.HasSuffix(filename,"."+strings.TrimPrefix(strings.ToLower(suffix),".")){return true}
	}
	return false
}
